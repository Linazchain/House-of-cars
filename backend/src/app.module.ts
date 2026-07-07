import { config } from 'dotenv';
config();

import { Module } from '@nestjs/common';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { PrismaModule } from './prisma/prisma.module';
import { VehiclesModule } from './vehicles/vehicles.module';
import { LocationsModule } from './locations/locations.module';
import { BookingsModule } from './bookings/bookings.module';
import { UploadsModule } from './uploads/uploads.module';
import { StationsModule } from './stations/stations.module';

@Module({
  imports: [PrismaModule, VehiclesModule, LocationsModule, BookingsModule, UploadsModule, StationsModule],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
