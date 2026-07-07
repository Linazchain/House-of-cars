import { Transform, Type } from 'class-transformer';
import { IsBoolean, IsOptional, IsString, MaxLength } from 'class-validator';

// Query params for GET /locations. Keeping this optional and additive so the
// endpoint's default response shape (a plain array) stays backward compatible
// with existing clients.
export class QueryLocationDto {
  @IsOptional()
  @IsString()
  @MaxLength(120)
  search?: string;

  @IsOptional()
  @Transform(({ value }) => value === 'false' ? false : value === 'true' ? true : value)
  @Type(() => Boolean)
  @IsBoolean()
  includeVehicles?: boolean = true;
}
