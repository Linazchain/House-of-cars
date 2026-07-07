"use strict";
var __decorate = (this && this.__decorate) || function (decorators, target, key, desc) {
    var c = arguments.length, r = c < 3 ? target : desc === null ? desc = Object.getOwnPropertyDescriptor(target, key) : desc, d;
    if (typeof Reflect === "object" && typeof Reflect.decorate === "function") r = Reflect.decorate(decorators, target, key, desc);
    else for (var i = decorators.length - 1; i >= 0; i--) if (d = decorators[i]) r = (c < 3 ? d(r) : c > 3 ? d(target, key, r) : d(target, key)) || r;
    return c > 3 && r && Object.defineProperty(target, key, r), r;
};
var __metadata = (this && this.__metadata) || function (k, v) {
    if (typeof Reflect === "object" && typeof Reflect.metadata === "function") return Reflect.metadata(k, v);
};
var LocationsService_1;
Object.defineProperty(exports, "__esModule", { value: true });
exports.LocationsService = void 0;
const common_1 = require("@nestjs/common");
const client_1 = require("@prisma/client");
const prisma_service_1 = require("../prisma/prisma.service");
let LocationsService = LocationsService_1 = class LocationsService {
    prisma;
    logger = new common_1.Logger(LocationsService_1.name);
    constructor(prisma) {
        this.prisma = prisma;
    }
    async create(createLocationDto) {
        try {
            return await this.prisma.location.create({ data: createLocationDto });
        }
        catch (error) {
            this.handlePrismaError(error, 'create', undefined);
        }
    }
    async findAll(query = {}) {
        const { search, includeVehicles = true } = query;
        return this.prisma.location.findMany({
            where: search
                ? {
                    OR: [
                        { name: { contains: search, mode: 'insensitive' } },
                        { address: { contains: search, mode: 'insensitive' } },
                    ],
                }
                : undefined,
            include: includeVehicles ? { vehicles: true } : undefined,
            orderBy: { name: 'asc' },
        });
    }
    async findOne(id) {
        const location = await this.prisma.location.findUnique({
            where: { id },
            include: { vehicles: true },
        });
        if (!location) {
            throw new common_1.NotFoundException(`Location with ID ${id} not found`);
        }
        return location;
    }
    async update(id, updateLocationDto) {
        await this.findOne(id);
        try {
            return await this.prisma.location.update({
                where: { id },
                data: updateLocationDto,
            });
        }
        catch (error) {
            this.handlePrismaError(error, 'update', id);
        }
    }
    async remove(id) {
        const location = await this.findOne(id);
        if (location.vehicles && location.vehicles.length > 0) {
            throw new common_1.ConflictException(`Cannot delete "${location.name}": it still has ${location.vehicles.length} vehicle(s) assigned. Reassign or remove them first.`);
        }
        try {
            await this.prisma.location.delete({ where: { id } });
        }
        catch (error) {
            this.handlePrismaError(error, 'delete', id);
        }
        return { id, deleted: true };
    }
    handlePrismaError(error, action, id) {
        if (error instanceof client_1.Prisma.PrismaClientKnownRequestError) {
            switch (error.code) {
                case 'P2025':
                    throw new common_1.NotFoundException(id ? `Location with ID ${id} not found` : 'Location not found');
                case 'P2003':
                    throw new common_1.ConflictException('This location is still referenced by other records and cannot be modified in that way.');
                case 'P2002':
                    throw new common_1.ConflictException('A location with those unique details already exists.');
            }
        }
        this.logger.error(`Failed to ${action} location${id ? ` (${id})` : ''}`, error);
        throw new common_1.InternalServerErrorException('Something went wrong while processing the location.');
    }
};
exports.LocationsService = LocationsService;
exports.LocationsService = LocationsService = LocationsService_1 = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [prisma_service_1.PrismaService])
], LocationsService);
//# sourceMappingURL=locations.service.js.map