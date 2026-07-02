import { Injectable, InternalServerErrorException } from '@nestjs/common';
import { createClient } from '@supabase/supabase-js';
import type { Express } from 'express';

@Injectable()
export class UploadsService {
  private supabase;

  constructor() {
    const url = process.env.SUPABASE_URL;
    const key = process.env.SUPABASE_SERVICE_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY;
    if (!url || !key) {
      throw new Error('Missing SUPABASE_URL or SUPABASE_SERVICE_KEY/SUPABASE_SERVICE_ROLE_KEY');
    }

    this.supabase = createClient(url, key, {
      auth: { persistSession: false },
      global: { fetch },
    });
  }

  async uploadVehicleImage(file: Express.Multer.File) {
    const bucket = process.env.SUPABASE_STORAGE_BUCKET || 'vehicle-images';
    const fileName = `vehicles/${Date.now()}-${file.originalname}`;

    // Ensure the bucket exists and is public
    const bucketList = await this.supabase.storage.listBuckets();
    if (bucketList.data?.find((item) => item.name === bucket) == null) {
      await this.supabase.storage.createBucket(bucket, { public: true });
    }

    const { data, error } = await this.supabase.storage
      .from(bucket)
      .upload(fileName, file.buffer, {
        cacheControl: 'public, max-age=31536000',
        upsert: false,
        contentType: file.mimetype,
      });

    if (error || !data) {
      console.error('Supabase upload failed:', error);
      throw new InternalServerErrorException(`Supabase upload failed: ${error?.message ?? 'unknown error'}`);
    }

    const { data: publicData } = this.supabase.storage
      .from(bucket)
      .getPublicUrl(data.path);

    if (!publicData || !publicData.publicUrl) {
      console.error('Failed to create public URL:', publicData);
      throw new InternalServerErrorException('Failed to create public URL');
    }

    return publicData.publicUrl;
  }
}
