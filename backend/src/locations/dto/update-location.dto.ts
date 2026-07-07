import { PartialType } from '@nestjs/mapped-types';
import { CreateLocationDto } from './create-location.dto';

// All fields optional for PATCH semantics — partial updates only touch
// the fields the client actually sends.
export class UpdateLocationDto extends PartialType(CreateLocationDto) {}
