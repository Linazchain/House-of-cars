"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const pg_1 = require("pg");
const adapter_pg_1 = require("@prisma/adapter-pg");
const client_1 = require("@prisma/client");
require("dotenv/config");
const pool = new pg_1.Pool({ connectionString: process.env.DIRECT_URL });
const adapter = new adapter_pg_1.PrismaPg(pool);
const prisma = new client_1.PrismaClient({ adapter });
async function main() {
    await prisma.payment.deleteMany({});
    await prisma.booking.deleteMany({});
    await prisma.vehicle.deleteMany({});
    await prisma.location.deleteMany({});
    console.log('Seeding locations...');
    const mainHub = await prisma.location.create({
        data: {
            name: 'Lusaka Main Showroom',
            address: 'Great East Road, Lusaka',
            latitude: -15.4167,
            longitude: 28.2833,
            parkingCapacity: 15,
        },
    });
    const airportHub = await prisma.location.create({
        data: {
            name: 'KK International Airport Station',
            address: 'Airport Road, Lusaka',
            latitude: -15.3308,
            longitude: 28.4526,
            parkingCapacity: 10,
        },
    });
    console.log('Seeding vehicles...');
    await prisma.vehicle.createMany({
        data: [
            {
                make: 'Toyota',
                model: 'Land Cruiser Prado',
                year: 2022,
                registration: 'ALB 4022',
                pricePerDay: 120.0,
                status: 'AVAILABLE',
                imageUrl: 'https://images.unsplash.com/photo-1511919884226-fd3cad34687c?auto=format&fit=crop&w=800&q=80',
                locationId: mainHub.id,
            },
            {
                make: 'Mercedes-Benz',
                model: 'C-Class',
                year: 2021,
                registration: 'BCA 9112',
                pricePerDay: 95.0,
                status: 'AVAILABLE',
                imageUrl: 'https://images.unsplash.com/photo-1493238792000-8113da705763?auto=format&fit=crop&w=800&q=80',
                locationId: mainHub.id,
            },
            {
                make: 'Ford',
                model: 'Ranger Raptor',
                year: 2023,
                registration: 'ZMD 7764',
                pricePerDay: 150.0,
                status: 'MAINTENANCE',
                imageUrl: 'https://images.unsplash.com/photo-1503376780353-7e6692767b70?auto=format&fit=crop&w=800&q=80',
                locationId: airportHub.id,
            },
        ],
    });
    console.log('Database seeded successfully! 🌱');
}
main()
    .catch((e) => {
    console.error(e);
    process.exit(1);
})
    .finally(async () => {
    await prisma.$disconnect();
});
//# sourceMappingURL=seed.js.map