from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.db import service_client

app = FastAPI()


class NewTrip(BaseModel):
    title: str = Field(min_length=1, max_length=200)


@app.post("/trips", status_code=201)
def create_trip(trip: NewTrip, user_id: UUID):
    return (service_client().table("trips")
            .insert({"title": trip.title, "user_id": str(user_id)})
            .execute().data[0])


@app.get("/trips")
def list_trips(user_id: UUID):
    return (service_client().table("trips").select("*")
            .eq("user_id", str(user_id))
            .execute().data)


@app.get("/trips/{trip_id}")
def get_trip(trip_id: UUID, user_id: UUID):
    # Trusts whatever user_id the browser sends.
    rows = (service_client().table("trips").select("*")
            .eq("id", str(trip_id)).eq("user_id", str(user_id))
            .execute().data)
    if not rows:
        raise HTTPException(404, "Trip not found")
    return rows[0]


@app.delete("/trips/{trip_id}")
def delete_trip(trip_id: UUID, user_id: UUID):
    rows = (service_client().table("trips").delete()
            .eq("id", str(trip_id)).eq("user_id", str(user_id))
            .execute().data)
    if not rows:
        raise HTTPException(404, "Trip not found")
    return {"deleted": str(trip_id)}
