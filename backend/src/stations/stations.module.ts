import { Module } from '@nestjs/common';
import { StationsService } from './stations.service';
import { StationsController, VehicleStationController } from './stations.controller';

@Module({
  controllers: [StationsController, VehicleStationController],
  providers: [StationsService],
})
export class StationsModule {}
