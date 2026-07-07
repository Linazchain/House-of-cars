import {
  IsInt,
  IsLatitude,
  IsLongitude,
  IsNotEmpty,
  IsOptional,
  IsString,
  Max,
  MaxLength,
  Min,
} from 'class-validator';
import { Type } from 'class-transformer';

export class CreateLocationDto {
  @IsString()
  @IsNotEmpty({ message: 'name is required' })
  @MaxLength(120)
  name!: string;

  @IsString()
  @IsNotEmpty({ message: 'address is required' })
  @MaxLength(255)
  address!: string;

  @Type(() => Number)
  @IsLatitude({ message: 'latitude must be a valid coordinate between -90 and 90' })
  latitude!: number;

  @Type(() => Number)
  @IsLongitude({ message: 'longitude must be a valid coordinate between -180 and 180' })
  longitude!: number;

  @IsOptional()
  @Type(() => Number)
  @IsInt({ message: 'parkingCapacity must be a whole number' })
  @Min(0, { message: 'parkingCapacity cannot be negative' })
  @Max(10000, { message: 'parkingCapacity is unrealistically large' })
  parkingCapacity?: number;
}
