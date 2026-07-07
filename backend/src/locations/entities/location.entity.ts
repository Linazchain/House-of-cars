import { Vehicle } from '@prisma/client';

// Mirrors the Prisma `Location` model. Kept as an explicit class (rather than
// re-exporting the Prisma type directly) so the API surface can diverge from
// the DB schema later (e.g. hiding internal fields) without touching callers.
export class Location {
  id!: string;
  name!: string;
  address!: string;
  latitude!: number;
  longitude!: number;
  parkingCapacity!: number;
  createdAt!: Date;
  updatedAt!: Date;
  vehicles?: Vehicle[];
}
