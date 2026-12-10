import os
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.auth import current_user
from app.db import user_client

app = FastAPI()

# Demo-only switch for the mutation matrix. Never do this in a real app.
LOCK_1_OFF = os.getenv("DISABLE_LOCK_1") == "true"


class NewTrip(BaseModel):
    title: str = Field(min_length=1, max_length=200)


@app.post("/trips", status_code=201)
def create_trip(trip: NewTrip, user: dict = Depends(current_user)):
    return (user_client(user["token"]).table("trips")
            .insert({"title": trip.title, "user_id": user["id"]})
            .execute().data[0])


@app.get("/trips")
def list_trips(user: dict = Depends(current_user)):
    q = user_client(user["token"]).table("trips").select("*")
    if not LOCK_1_OFF:
        q = q.eq("user_id", user["id"])
    return q.execute().data


@app.get("/trips/{trip_id}")
def get_trip(trip_id: UUID, user: dict = Depends(current_user)):
    q = user_client(user["token"]).table("trips").select("*").eq("id", str(trip_id))
    if not LOCK_1_OFF:
        q = q.eq("user_id", user["id"])  # Lock 1: filter by the PROVEN user
    rows = q.execute().data
    if not rows:
        raise HTTPException(404, "Trip not found")  # 404, not 403: don't confirm it exists
    return rows[0]


@app.delete("/trips/{trip_id}")
def delete_trip(trip_id: UUID, user: dict = Depends(current_user)):
    q = user_client(user["token"]).table("trips").delete().eq("id", str(trip_id))
    if not LOCK_1_OFF:
        q = q.eq("user_id", user["id"])
    rows = q.execute().data
    if not rows:
        raise HTTPException(404, "Trip not found")
    return {"deleted": str(trip_id)}
