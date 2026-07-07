import { PrismaService } from '../prisma/prisma.service';
import { CreateLocationDto } from './dto/create-location.dto';
import { UpdateLocationDto } from './dto/update-location.dto';
import { QueryLocationDto } from './dto/query-location.dto';
export declare class LocationsService {
    private readonly prisma;
    private readonly logger;
    constructor(prisma: PrismaService);
    create(createLocationDto: CreateLocationDto): Promise<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }>;
    findAll(query?: QueryLocationDto): Promise<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }[]>;
    findOne(id: string): Promise<{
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
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }>;
    update(id: string, updateLocationDto: UpdateLocationDto): Promise<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }>;
    remove(id: string): Promise<{
        id: string;
        deleted: boolean;
    }>;
    private handlePrismaError;
}
