import { Controller, Get, Post, Patch, Param, Body } from '@nestjs/common';
import { StationsService } from './stations.service';

@Controller('stations')
export class StationsController {
  constructor(private readonly stationsService: StationsService) {}

  @Get()
  findAll() {
    return this.stationsService.findAll();
  }

  @Post()
  create(@Body() createStationDto: any) {
    return this.stationsService.create(createStationDto);
  }
}

@Controller('vehicles')
export class VehicleStationController {
  constructor(private readonly stationsService: StationsService) {}

  @Patch(':id/assign')
  assignToStation(
    @Param('id') vehicleId: string,
    @Body() assignDto: { stationId: string },
  ) {
    return this.stationsService.assignVehicle(vehicleId, assignDto.stationId);
  }
}
