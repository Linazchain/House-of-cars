import { StationsService } from './stations.service';
export declare class StationsController {
    private readonly stationsService;
    constructor(stationsService: StationsService);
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
    create(createStationDto: any): Promise<{
        id: string;
        name: string;
        address: string;
        latitude: number;
        longitude: number;
        createdAt: Date;
        updatedAt: Date;
    }>;
}
export declare class VehicleStationController {
    private readonly stationsService;
    constructor(stationsService: StationsService);
    assignToStation(vehicleId: string, assignDto: {
        stationId: string;
    }): Promise<{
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
