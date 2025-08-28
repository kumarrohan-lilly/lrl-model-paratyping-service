from enum import Enum
import pkgutil
from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel

# Add all the model modules creatd in the models directory 
# you would like to register to this list
import app.models.paratypingmodel
MODELS = [
    app.models.paratypingmodel
]

# End models list

    
###########################################################
# DO NOT MODIFY THE FOLLOWING CODE
###########################################################


router = APIRouter()


for model in MODELS:    
        router.add_api_route(
            "/{version}/" + model.MODEL_NAME, 
            model.model_executor, methods=["POST"],
            tags=["ml.lilly.com/register=dynamic-model-v1"],
            summary=model.MODEL_SHORT_DESCRIPTION,
            description=model.MODEL_LONG_DESCRIPTION)