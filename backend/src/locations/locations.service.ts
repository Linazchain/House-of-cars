import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class LocationsService {
  constructor(private prisma: PrismaService) {}

  create(data: any) {
    return this.prisma.location.create({ data });
  }

  findAll() {
    // We must explicitly include the vehicles array so the frontend dashboard can map them
    return this.prisma.location.findMany({
      include: {
        vehicles: true, 
      }
    });
  }

  findOne(id: string) {
    return this.prisma.location.findUnique({
      where: { id },
      include: { vehicles: true }
    });
  }

  update(id: string, data: any) {
    return this.prisma.location.update({
      where: { id },
      data,
    });
  }

  remove(id: string) {
    return this.prisma.location.delete({
      where: { id },
    });
  }
}
