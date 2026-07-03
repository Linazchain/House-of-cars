import { LocationsService } from './locations.service';
export declare class LocationsController {
    private readonly locationsService;
    constructor(locationsService: LocationsService);
    create(createLocationDto: any): import("@prisma/client").Prisma.Prisma__LocationClient<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }, never, import("@prisma/client/runtime/client").DefaultArgs, import("@prisma/client").Prisma.PrismaClientOptions>;
    findAll(): import("@prisma/client").Prisma.PrismaPromise<({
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
    })[]>;
    findOne(id: string): import("@prisma/client").Prisma.Prisma__LocationClient<({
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
    }) | null, null, import("@prisma/client/runtime/client").DefaultArgs, import("@prisma/client").Prisma.PrismaClientOptions>;
    update(id: string, updateLocationDto: any): import("@prisma/client").Prisma.Prisma__LocationClient<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }, never, import("@prisma/client/runtime/client").DefaultArgs, import("@prisma/client").Prisma.PrismaClientOptions>;
    remove(id: string): import("@prisma/client").Prisma.Prisma__LocationClient<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        parkingCapacity: number;
        createdAt: Date;
        updatedAt: Date;
    }, never, import("@prisma/client/runtime/client").DefaultArgs, import("@prisma/client").Prisma.PrismaClientOptions>;
}
