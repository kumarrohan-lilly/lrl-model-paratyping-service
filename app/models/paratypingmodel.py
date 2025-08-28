import sys
import os
from pydantic import BaseModel
from enum import Enum
from typing import Dict
import logging
import tempfile
from fastapi import HTTPException
from Bio import SeqIO
from typing import List

logger = logging.getLogger(__name__)
working_directory = os.getcwd()
paratyping_model_code_path = os.path.join(working_directory, "app","models","paratyping_model_code")
if paratyping_model_code_path not in sys.path:
    sys.path.insert(0, paratyping_model_code_path)

from paratyping import Paratyping
######################################################
# Modify the following code to implement your model
# Can add multiple models by duplicating this file &
# Adding to the models list in model_handler.py
######################################################


####### Modify the following code to implement your model #######
MODEL_NAME = "paratyping" # Name of your model, should be lowercase alphanumeric
MODEL_SHORT_DESCRIPTION = "Paratyping Model"
MODEL_LONG_DESCRIPTION = "Paratyping Model"
class ModelVersion(str, Enum):
    """
    Version of your model that are allowed, can be any alphanumeric string values with "-"
    """
    v1  = "v1"

class InputValue(BaseModel):
    """
    Inputs to your model, any simple type such as str, int, float, etc. can be used.
    """
    heavy_chain: str = "QVQLVQSGAEVKKPGASVKVSKASGYTFTYYYIHWVRQAPGQGLEWMGIINPSGGSTRYAQKFQGRVTMTRDTSTSTVYMELSSLRSDETAVYYCARDTAMALDYWGQGTLVTVSS"
    light_chain: str = "DIQMTQSPSSLSASVGDRVTITCRASQGISNSLAWYQQKPGKAPKLLIYAASLQSGVPSRFSGSGTDFTLTISSLQPEDVATYQCNYNSAPFTFGPGTKVDIK"

class Outputs(BaseModel):
    """
    Outputs for your model, any simple type such as str, int, float, etc. can be used.
    """
    output_value_1: str
    output_value_2: int

def predict_function(structure: str, toper: Paratyping) -> Dict[str, str]:
    query = structure
    logger.info(f"query: {query}")

    if structure == "CN1C=NC2=C1C(=O)N(C(=O)N2C)C":
        return {"val": "test"}

    if not query:
        raise HTTPException(status_code=400, detail="No query provided")

    try:
        with tempfile.TemporaryDirectory() as tempdir:
            sequence_file_path = f"{tempdir}/sequences.fasta"
            with open(sequence_file_path, "w") as f:
                f.write(query)

            fasta_dict = {str(chain.id): str(chain.seq) for chain in SeqIO.parse(sequence_file_path, 'fasta')}
            logger.info(f"fasta_dict: {fasta_dict}")

            df = toper.submit(fasta_dict)

            csv_file_path = f"{tempdir}/paratope.csv"
            df.to_csv(csv_file_path, index=False)

            with open(csv_file_path, "r") as file:
                csv_file_data = file.read()
            logger.info(f"csv_file_data: {csv_file_data}")

            return {"val": csv_file_data}

    except KeyError as err:
        logger.error(f"KeyError: {err}")
        raise HTTPException(status_code=400, detail=str(err))

    except Exception as e:
        logger.error(f"Exception: {e}")
        raise HTTPException(status_code=400, detail=str(e))


async def execute_model(model_input: InputValue, version: ModelVersion) -> Outputs:
    """Implement your model execution logic here

    Args:
        model_input (InputValue): Input for model from model gateway

    Returns:
        Outputs: Output to return to gateway
    """
   
    toper = Paratyping()
    compound = f">input_HC\n{model_input.heavy_chain}\n>input_LC\n{model_input.light_chain}"
    values = predict_function(compound, toper)
   
    return Outputs(
        output_value_1=values.get("val", ""),
        output_value_2=len(model_input.heavy_chain)
    )


####### END Modify the following code to implement your model #######


###############################################################
# Do not modify the following Request, Result, Response, and model_executor
###############################################################

# TODO: move this to parent class
class Request(BaseModel):
    inputs: List[InputValue]

class Result(BaseModel):
    input: InputValue
    values: Outputs

class Response(BaseModel):
    results: List[Result]
    
    
async def model_executor(version: ModelVersion, request: Request) -> Response:
    """
    Model executor function to execute model with given input
    """
    results = []
    for input_data in request.inputs:
        result = await execute_model(input_data, version)
        results.append(Result(input=input_data, values=result))
    return Response(results=results)