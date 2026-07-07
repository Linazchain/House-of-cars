import { ConflictException, NotFoundException } from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { LocationsService } from './locations.service';
import { PrismaService } from '../prisma/prisma.service';

describe('LocationsService', () => {
  const buildService = (overrides: Record<string, unknown> = {}) => {
    const prisma = {
      location: {
        create: jest.fn(),
        findMany: jest.fn(),
        findUnique: jest.fn(),
        update: jest.fn(),
        delete: jest.fn(),
      },
      ...overrides,
    } as unknown as PrismaService;

    return { prisma, service: new LocationsService(prisma) };
  };

  it('creates a location with the supplied payload', async () => {
    const { prisma, service } = buildService();
    (prisma.location.create as jest.Mock).mockResolvedValue({ id: 'loc-1' });

    const dto = { name: 'CBD Hub', address: '1 Cairo Rd', latitude: -15.41, longitude: 28.28 };
    const result = await service.create(dto as any);

    expect(prisma.location.create).toHaveBeenCalledWith({ data: dto });
    expect(result).toEqual({ id: 'loc-1' });
  });

  it('lists locations with vehicles included by default', async () => {
    const { prisma, service } = buildService();
    (prisma.location.findMany as jest.Mock).mockResolvedValue([{ id: 'loc-1' }]);

    const result = await service.findAll();

    expect(prisma.location.findMany).toHaveBeenCalledWith(
      expect.objectContaining({ include: { vehicles: true } }),
    );
    expect(result).toEqual([{ id: 'loc-1' }]);
  });

  it('throws NotFoundException when a location does not exist', async () => {
    const { prisma, service } = buildService();
    (prisma.location.findUnique as jest.Mock).mockResolvedValue(null);

    await expect(service.findOne('missing-id')).rejects.toBeInstanceOf(NotFoundException);
  });

  it('refuses to delete a location that still has vehicles assigned', async () => {
    const { prisma, service } = buildService();
    (prisma.location.findUnique as jest.Mock).mockResolvedValue({
      id: 'loc-1',
      name: 'CBD Hub',
      vehicles: [{ id: 'veh-1' }],
    });

    await expect(service.remove('loc-1')).rejects.toBeInstanceOf(ConflictException);
    expect(prisma.location.delete).not.toHaveBeenCalled();
  });

  it('deletes a location with no vehicles assigned', async () => {
    const { prisma, service } = buildService();
    (prisma.location.findUnique as jest.Mock).mockResolvedValue({
      id: 'loc-1',
      name: 'CBD Hub',
      vehicles: [],
    });
    (prisma.location.delete as jest.Mock).mockResolvedValue({ id: 'loc-1' });

    const result = await service.remove('loc-1');

    expect(prisma.location.delete).toHaveBeenCalledWith({ where: { id: 'loc-1' } });
    expect(result).toEqual({ id: 'loc-1', deleted: true });
  });

  it('translates a Prisma "not found" error into a NotFoundException on update', async () => {
    const { prisma, service } = buildService();
    (prisma.location.findUnique as jest.Mock).mockResolvedValue({ id: 'loc-1', vehicles: [] });
    (prisma.location.update as jest.Mock).mockRejectedValue(
      new Prisma.PrismaClientKnownRequestError('Record not found', {
        code: 'P2025',
        clientVersion: '7.8.0',
      }),
    );

    await expect(service.update('loc-1', { name: 'New Name' } as any)).rejects.toBeInstanceOf(
      NotFoundException,
    );
  });
});
