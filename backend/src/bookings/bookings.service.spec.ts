import { BookingsService } from './bookings.service';
import { PrismaService } from '../prisma/prisma.service';

describe('BookingsService', () => {
  it('creates a booking with the supplied booking payload', async () => {
    const prisma = {
      booking: {
        create: jest.fn().mockResolvedValue({ id: 'booking-1' }),
      },
    } as unknown as PrismaService;

    const service = new BookingsService(prisma);

    const result = await service.create({
      customerName: 'Ada Lovelace',
      customerEmail: 'ada@example.com',
      customerPhone: '+260971234567',
      startDate: '2026-07-10T00:00:00.000Z',
      endDate: '2026-07-12T00:00:00.000Z',
      totalPrice: 240,
      vehicleId: 'vehicle-1',
    });

    expect(prisma.booking.create).toHaveBeenCalledWith({
      data: {
        customerName: 'Ada Lovelace',
        customerEmail: 'ada@example.com',
        customerPhone: '+260971234567',
        startDate: new Date('2026-07-10T00:00:00.000Z'),
        endDate: new Date('2026-07-12T00:00:00.000Z'),
        totalPrice: 240,
        vehicleId: 'vehicle-1',
      },
    });
    expect(result).toEqual({ id: 'booking-1' });
  });
});
