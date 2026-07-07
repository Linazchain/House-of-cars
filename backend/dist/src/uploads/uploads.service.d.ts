export declare class UploadsService {
    private supabase;
    constructor();
    uploadVehicleImage(file: Express.Multer.File): Promise<string>;
}
