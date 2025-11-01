import motor.motor_asyncio
from bson.objectid import ObjectId

MONGO_DETAILS = "mongodb://localhost:27017"

client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_DETAILS)

database = client.neuroai

report_collection = database.get_collection("reports")


def report_helper(report) -> dict:
    return {
        "id": str(report["_id"]),
        "patient_id": report["patient_id"],
        "patient_name": report["patient_name"],
        "age": report["age"],
        "gender": report["gender"],
        "referring_doctor_id": report["referring_doctor_id"],
        "referring_doctor_name": report["referring_doctor_name"],
        "submitted_by": report["submitted_by"],
        "mri_image": report["mri_image"],
        "ai_prediction": report["ai_prediction"],
        "status": report["status"],
        "created_at": report["created_at"],
        "reviewed_at": report["reviewed_at"],
    }


async def retrieve_reports():
    reports = []
    async for report in report_collection.find():
        reports.append(report_helper(report))
    return reports


async def add_report(report_data: dict) -> dict:
    report = await report_collection.insert_one(report_data)
    new_report = await report_collection.find_one({"_id": report.inserted_id})
    return report_helper(new_report)


async def retrieve_report(id: str) -> dict:
    report = await report_collection.find_one({"_id": ObjectId(id)})
    if report:
        return report_helper(report)


async def update_report(id: str, data: dict):
    if len(data) < 1:
        return False
    report = await report_collection.find_one({"_id": ObjectId(id)})
    if report:
        updated_report = await report_collection.update_one(
            {"_id": ObjectId(id)}, {"$set": data}
        )
        if updated_report:
            return True
        return False


async def delete_report(id: str):
    report = await report_collection.find_one({"_id": ObjectId(id)})
    if report:
        await report_collection.delete_one({"_id": ObjectId(id)})
        return True
