import { Vehicle } from '@prisma/client';
export declare class Location {
    id: string;
    name: string;
    address: string;
    latitude: number;
    longitude: number;
    parkingCapacity: number;
    createdAt: Date;
    updatedAt: Date;
    vehicles?: Vehicle[];
}
