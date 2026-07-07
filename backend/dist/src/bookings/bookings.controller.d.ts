import { BookingsService } from './bookings.service';
export declare class BookingsController {
    private readonly bookingsService;
    constructor(bookingsService: BookingsService);
    create(createBookingDto: any): import("@prisma/client").Prisma.Prisma__BookingClient<{
        id: string;
        createdAt: Date;
        updatedAt: Date;
        status: string;
        vehicleId: string;
        customerName: string;
        customerEmail: string;
        customerPhone: string;
        startDate: Date;
        endDate: Date;
        totalPrice: number;
        userId: string | null;
    }, never, import("@prisma/client/runtime/client").DefaultArgs, import("@prisma/client").Prisma.PrismaClientOptions>;
    findAll(): import("@prisma/client").Prisma.PrismaPromise<{
        id: string;
        createdAt: Date;
        updatedAt: Date;
        status: string;
        vehicleId: string;
        customerName: string;
        customerEmail: string;
        customerPhone: string;
        startDate: Date;
        endDate: Date;
        totalPrice: number;
        userId: string | null;
    }[]>;
    update(id: string, updateBookingDto: any): import("@prisma/client").Prisma.Prisma__BookingClient<{
        id: string;
        createdAt: Date;
        updatedAt: Date;
        status: string;
        vehicleId: string;
        customerName: string;
        customerEmail: string;
        customerPhone: string;
        startDate: Date;
        endDate: Date;
        totalPrice: number;
        userId: string | null;
    }, never, import("@prisma/client/runtime/client").DefaultArgs, import("@prisma/client").Prisma.PrismaClientOptions>;
}
