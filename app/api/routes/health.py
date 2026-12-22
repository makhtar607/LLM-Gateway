from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/health", summary="Health Check", description="Check the health of the API."
)
def health_check():
    return {"status": "OK"}
