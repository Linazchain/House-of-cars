import { PrismaService } from '../prisma/prisma.service';
export declare class VehiclesService {
    private prisma;
    constructor(prisma: PrismaService);
    create(data: any): Promise<{
        id: string;
        createdAt: Date;
        updatedAt: Date;
        make: string;
        model: string;
        year: number;
        registration: string;
        imageUrl: string | null;
        status: import("@prisma/client").$Enums.VehicleStatus;
        mileage: number;
        pricePerDay: number;
        locationId: string;
        stationId: string | null;
    }>;
    findAll(): Promise<({
        location: {
            id: string;
            name: string;
            address: string;
            latitude: number;
            longitude: number;
            parkingCapacity: number;
            createdAt: Date;
            updatedAt: Date;
        };
    } & {
        id: string;
        createdAt: Date;
        updatedAt: Date;
        make: string;
        model: string;
        year: number;
        registration: string;
        imageUrl: string | null;
        status: import("@prisma/client").$Enums.VehicleStatus;
        mileage: number;
        pricePerDay: number;
        locationId: string;
        stationId: string | null;
    })[]>;
    findOne(id: string): Promise<{
        location: {
            id: string;
            name: string;
            address: string;
            latitude: number;
            longitude: number;
            parkingCapacity: number;
            createdAt: Date;
            updatedAt: Date;
        };
    } & {
        id: string;
        createdAt: Date;
        updatedAt: Date;
        make: string;
        model: string;
        year: number;
        registration: string;
        imageUrl: string | null;
        status: import("@prisma/client").$Enums.VehicleStatus;
        mileage: number;
        pricePerDay: number;
        locationId: string;
        stationId: string | null;
    }>;
    update(id: string, data: any): Promise<{
        id: string;
        createdAt: Date;
        updatedAt: Date;
        make: string;
        model: string;
        year: number;
        registration: string;
        imageUrl: string | null;
        status: import("@prisma/client").$Enums.VehicleStatus;
        mileage: number;
        pricePerDay: number;
        locationId: string;
        stationId: string | null;
    }>;
    remove(id: string): Promise<{
        id: string;
        createdAt: Date;
        updatedAt: Date;
        make: string;
        model: string;
        year: number;
        registration: string;
        imageUrl: string | null;
        status: import("@prisma/client").$Enums.VehicleStatus;
        mileage: number;
        pricePerDay: number;
        locationId: string;
        stationId: string | null;
    }>;
}
