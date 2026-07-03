import { PrismaService } from '../prisma/prisma.service';
export declare class StationsService {
    private prisma;
    constructor(prisma: PrismaService);
    findAll(): Promise<({
        vehicles: {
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
        }[];
    } & {
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        createdAt: Date;
        updatedAt: Date;
    })[]>;
    create(data: any): Promise<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        createdAt: Date;
        updatedAt: Date;
    }>;
    assignVehicle(vehicleId: string, stationId: string): Promise<{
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
