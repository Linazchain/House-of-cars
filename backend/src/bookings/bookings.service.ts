import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class BookingsService {
  constructor(private prisma: PrismaService) {}

  create(data: any) {
    return this.prisma.booking.create({
      data: {
        customerName: data.customerName,
        customerEmail: data.customerEmail,
        customerPhone: data.customerPhone,
        startDate: new Date(data.startDate),
        endDate: new Date(data.endDate),
        totalPrice: Number(data.totalPrice),
        vehicleId: data.vehicleId,
      },
    });
  }

  findAll() {
    return this.prisma.booking.findMany({
      orderBy: { createdAt: 'desc' },
    });
  }

  update(id: string, data: any) {
    return this.prisma.booking.update({
      where: { id },
      data: {
        status: data.status,
      },
    });
  }
}
