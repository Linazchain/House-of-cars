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
Object.defineProperty(exports, "__esModule", { value: true });
exports.UploadsService = void 0;
const common_1 = require("@nestjs/common");
const supabase_js_1 = require("@supabase/supabase-js");
let UploadsService = class UploadsService {
    supabase;
    constructor() {
        const url = process.env.SUPABASE_URL;
        const key = process.env.SUPABASE_SERVICE_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY;
        if (!url || !key) {
            throw new Error('Missing SUPABASE_URL or SUPABASE_SERVICE_KEY/SUPABASE_SERVICE_ROLE_KEY');
        }
        this.supabase = (0, supabase_js_1.createClient)(url, key, {
            auth: { persistSession: false },
            global: { fetch },
        });
    }
    async uploadVehicleImage(file) {
        const bucket = process.env.SUPABASE_STORAGE_BUCKET || 'vehicle-images';
        const fileName = `vehicles/${Date.now()}-${file.originalname}`;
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
            throw new common_1.InternalServerErrorException(`Supabase upload failed: ${error?.message ?? 'unknown error'}`);
        }
        const { data: publicData } = this.supabase.storage
            .from(bucket)
            .getPublicUrl(data.path);
        if (!publicData || !publicData.publicUrl) {
            console.error('Failed to create public URL:', publicData);
            throw new common_1.InternalServerErrorException('Failed to create public URL');
        }
        return publicData.publicUrl;
    }
};
exports.UploadsService = UploadsService;
exports.UploadsService = UploadsService = __decorate([
    (0, common_1.Injectable)(),
    __metadata("design:paramtypes", [])
], UploadsService);
//# sourceMappingURL=uploads.service.js.map