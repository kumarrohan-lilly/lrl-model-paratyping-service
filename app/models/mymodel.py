
from pydantic import BaseModel
from enum import Enum

######################################################
# Modify the following code to implement your model
# Can add multiple models by duplicating this file &
# Adding to the models list in model_handler.py
######################################################


####### Modify the following code to implement your model #######
MODEL_NAME = "mymodelname" # Name of your model, should be lowercase alphanumeric
MODEL_SHORT_DESCRIPTION = "My Model Short Summary"
MODEL_LONG_DESCRIPTION = "My Model Long Description"
class ModelVersion(str, Enum):
    """
    Version of your model that are allowed, can be any alphanumeric string values with "-"
    """
    v1  = "v1"

class InputValue(BaseModel):
    """
    Inputs to your model, any simple type such as str, int, float, etc. can be used.
    """
    input_value_1: str
    input_value_2: int

class Outputs(BaseModel):
    """
    Outputs for your model, any simple type such as str, int, float, etc. can be used.
    """
    output_value_1: str
    output_value_2: int
    
async def execute_model(model_input: InputValue, version: ModelVersion) -> Outputs:
    """Implement your model execution logic here

    Args:
        model_input (InputValue): Input for model from model gateway

    Returns:
        Outputs: Output to return to gateway
    """
    return Outputs(
        output_value_1=model_input.input_value_1 + "some response", 
        output_value_2=model_input.input_value_2 + 123
    )
####### END Modify the following code to implement your model #######


###############################################################
# Do not modify the following Request, Result, Response, and model_executor
###############################################################

# TODO: move this to parent class
class Request(BaseModel):
    inputs: list[InputValue]

class Result(BaseModel):
    input: InputValue
    values: Outputs

class Response(BaseModel):
    results: list[Result]
    
    
async def model_executor(version: ModelVersion, request: Request) -> Response:
    """
    Model executor function to execute model with given input
    """
    results = []
    for input_data in request.inputs:
        result = await execute_model(input_data, version)
        results.append(Result(input=input_data, values=result))
    return Response(results=results)