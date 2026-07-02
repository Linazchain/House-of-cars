import 'dotenv/config';
import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);
  
  // Enable CORS so our Next.js frontend can talk to the backend
  app.enableCors({
    origin: '*', // In production, replace with your explicit domain
    methods: 'GET,HEAD,PUT,PATCH,POST,DELETE',
    credentials: true,
  });

  // Shift to 3001 to keep port 3000 completely free for Next.js
  await app.listen(3001);
  console.log('Backend engine roaring on http://localhost:3001 🚀');
}
bootstrap();
