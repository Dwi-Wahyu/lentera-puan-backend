from pydantic import BaseModel
from typing import Optional

class UpdateConfigRequest(BaseModel):
    agencyName: Optional[str] = None
    region: Optional[str] = None
    maintenanceMode: Optional[bool] = None
