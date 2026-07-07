import {
  ConflictException,
  Injectable,
  InternalServerErrorException,
  Logger,
  NotFoundException,
} from '@nestjs/common';
import { Prisma } from '@prisma/client';
import { PrismaService } from '../prisma/prisma.service';
import { CreateLocationDto } from './dto/create-location.dto';
import { UpdateLocationDto } from './dto/update-location.dto';
import { QueryLocationDto } from './dto/query-location.dto';

@Injectable()
export class LocationsService {
  private readonly logger = new Logger(LocationsService.name);

  constructor(private readonly prisma: PrismaService) {}

  async create(createLocationDto: CreateLocationDto) {
    try {
      return await this.prisma.location.create({ data: createLocationDto });
    } catch (error) {
      this.handlePrismaError(error, 'create', undefined);
    }
  }

  async findAll(query: QueryLocationDto = {}) {
    const { search, includeVehicles = true } = query;

    return this.prisma.location.findMany({
      where: search
        ? {
            OR: [
              { name: { contains: search, mode: 'insensitive' } },
              { address: { contains: search, mode: 'insensitive' } },
            ],
          }
        : undefined,
      include: includeVehicles ? { vehicles: true } : undefined,
      orderBy: { name: 'asc' },
    });
  }

  async findOne(id: string) {
    const location = await this.prisma.location.findUnique({
      where: { id },
      include: { vehicles: true },
    });

    if (!location) {
      throw new NotFoundException(`Location with ID ${id} not found`);
    }

    return location;
  }

  async update(id: string, updateLocationDto: UpdateLocationDto) {
    // Confirm the record exists first so we always return a clean 404
    // instead of surfacing a raw Prisma "record not found" error.
    await this.findOne(id);

    try {
      return await this.prisma.location.update({
        where: { id },
        data: updateLocationDto,
      });
    } catch (error) {
      this.handlePrismaError(error, 'update', id);
    }
  }

  async remove(id: string) {
    const location = await this.findOne(id);

    if (location.vehicles && location.vehicles.length > 0) {
      throw new ConflictException(
        `Cannot delete "${location.name}": it still has ${location.vehicles.length} vehicle(s) assigned. Reassign or remove them first.`,
      );
    }

    try {
      await this.prisma.location.delete({ where: { id } });
    } catch (error) {
      this.handlePrismaError(error, 'delete', id);
    }

    return { id, deleted: true };
  }

  /**
   * Translates known Prisma error codes into meaningful HTTP exceptions
   * instead of letting raw database errors leak to API consumers.
   */
  private handlePrismaError(error: unknown, action: string, id?: string): never {
    if (error instanceof Prisma.PrismaClientKnownRequestError) {
      switch (error.code) {
        case 'P2025':
          throw new NotFoundException(
            id ? `Location with ID ${id} not found` : 'Location not found',
          );
        case 'P2003':
          throw new ConflictException(
            'This location is still referenced by other records and cannot be modified in that way.',
          );
        case 'P2002':
          throw new ConflictException('A location with those unique details already exists.');
      }
    }

    this.logger.error(`Failed to ${action} location${id ? ` (${id})` : ''}`, error as Error);
    throw new InternalServerErrorException('Something went wrong while processing the location.');
  }
}
