import 'dotenv/config';
import { NestFactory } from '@nestjs/core';
import { ValidationPipe } from '@nestjs/common';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);

  // Validate and sanitize every incoming request body/query against its DTO.
  // whitelist strips unknown properties, forbidNonWhitelisted rejects them
  // outright, and transform coerces primitives (e.g. query strings -> numbers).
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      forbidNonWhitelisted: true,
      transform: true,
      transformOptions: { enableImplicitConversion: true },
    }),
  );

  // Enable CORS so our Next.js frontend can talk to the backend
  app.enableCors({
    origin: process.env.CORS_ORIGIN?.split(',') ?? '*', // In production, set CORS_ORIGIN to your explicit domain(s)
    methods: 'GET,HEAD,PUT,PATCH,POST,DELETE',
    credentials: true,
  });

  // Shift to 3001 to keep port 3000 completely free for Next.js
  await app.listen(3001);
  console.log('Backend engine roaring on http://localhost:3001 🚀');
}
bootstrap();
