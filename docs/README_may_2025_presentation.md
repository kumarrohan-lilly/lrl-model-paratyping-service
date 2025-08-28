# Presentation Notes May 16, 2025

### Model setup in Model Gateway (MG) using new template repository.

Presentation Notes – 5/16/2025

 

Demonstrate using the new GitHub template repo ([lrl-model-gateway-model-template](https://github.com/EliLillyCo/lrl-model-gateway-model-template) ) to install a new model in the Model Gateway (MG).

 
Preliminary notes:
* The model demonstrated was Thermal Stability, a simple installation.
* Does not use external storage (model data is within the docker image).
* Does not use GPUs (uses AWS serverless compute)
* This readme document was edited to be more generic (not specific to Thermal Stability)
* A document more specific to Thermal Stability can be found [here.](https://github.com/EliLillyCo/lrl-poc-cw-tm-stability/blob/main/docs/README_may_2025_presentation.md)


### Acknowledgements:
* Jiangyan Feng – Thermal Stability model code author<br><br>
<b>Model Gateway team:</b>
* Nathan Morin
* Harsh Khirwal
* Allen Wu
* Ben Wilkerson
* Ayman Boland


The focus of this document is the Model Gateway and how to use a new GitHub repository template to aid in the implementation of a new model.

<img src="./images/presentation_data_flow.jpeg" alt="Data Flow Diagram" width="1000">

Some notes:

* Models, represented by Tm (Thermal Stability for example) in above diagram, are part of Model Gateway
* Model Gateway is part of (a namespace of) Lilly’s CATS platform.
* [CATS Documentation](https://cats.lilly.com/guide/)
* A Client (any client) communicates with the Model Gateway via API calls, which in turn communicates with the model via API calls.
* Recent changes in the Model Gateway and the new template eliminates the need for base64 encoding/decoding input and output data.


<img src="./images/presentation_project_folders.jpeg" alt="Project folders in the CATS GitHub repository" width="1000">

Summary of the steps to install a model into Model Gateway
* A prerequisite is to have the model code from the model code author
* Fork the template repo ( lrl-model-gateway-model-template )
* Open the forked repo in Codespaces – test default code
* Change code to support your models code (example: Thermal Stability)
* Test the new model’s code in Codespaces
* Push new code to the new repo’s main branch to trigger the GitHub action to push the docker image to AWS ECR.
* In Codespaces use the “make generate_templates” command to create the Kubernetes config file.
* Add the new Kubernetes config file to the CATS repo and contact the Model Gateway superusers (Nathan Morin, Allen Wu) to grant model owner rights.
* Test the Model Gateway implementation.

But first why do we need a new repository for each model?

<img src="./images/presentation_repositorys.jpeg" alt="Repository schema" width="1000">

By convention Kubernetes configuration files are kept in a separate repository than the application code for the many apps it hosts. 

Each app has its own repository and each is responsible for pushing a docker image to the image repository (AWS EKS).

### Step 1 – have the model code ready to put into the new repo for MG model.

The May 2025 presentation used, as an example, the Thermal Stability code by Jiangyan Feng found here: https://github.com/EliLillyCo/LRL_CompBio_Thermal_stability


### Step 2 – Fork [lrl-model-gateway-model-template](https://github.com/EliLillyCo/lrl-model-gateway-model-template) into a new repository

<img src="./images/presentation_template_repo.jpeg" alt="lrl-model-gateway-model-template repository" width="1000">

The owner of the new fork needs to be changed to “EliLillyCo”

<img src="./images/presentation_create_fork.jpeg" alt="fork lrl-model-gateway-model-template repository" width="1000">

Follow prerequisites for setting up your repo to use with CATS https://cats.lilly.com/guide/Prerequisites

Make sure you have write access to LRL_light_k8s_infra_apps by following this link to request membership: [LRL_light_k8s_infra_write · EliLillyCo Team](https://github.com/orgs/EliLillyCo/teams/lrl_light_k8s_infra_write) .

You will want the ability to approve pull requests, so follow this link to request access [lrl-md3 · EliLillyCo Team](https://github.com/orgs/EliLillyCo/teams/lrl-md3). You will also need a coworker to approve your pull requests.

The “light_apps” team must be added to the repo as an ADMIN.  It should be there, but add it if not.

<img src="./images/presentation_repo_membership.jpeg" alt="Add light_apps as admin to repository" width="1000">

Once the "light_apps" team is added as an "Admin" to the new repository, the GitHub Action secrets (needed for the workflow to push the docker image to AWS ECR) are added by the CATS credential service within 2 hours.

### Step 3 - Open the forked repo in codespaces – test default code

<img src="./images/presentation_codespaces1.jpeg" alt="Open Codespaces" width="1000">

<img src="./images/presentation_codespaces2.jpeg" alt="Configure Codespaces" width="1000">

At the terminal prompt in Codespaces:

 

$ <b>make build</b>  	# to build the docker image for testing

$ <b>make up</b>  		# to start the FastAPI application that runs the “hello world model”

Then press the OPEN IN BROWSER button that appears.

<img src="./images/presentation_test1.jpeg" alt="FastAPI submit" width="1000">

<img src="./images/presentation_test2.jpeg" alt="FastAPI response" width="1000">

### Step 4 - Change code to support your models code (example: Thermal Stability)

 

Summary:
* Create a dev branch.
* Update the requirements.txt file to have the dependencies needed to run the model code.
* The ./app/models/mymodel.py python script will be modified to manage input and output to/from Model Gateway processes.
    * Transformations of input data before executing the model code.
    * Transformations of model code results before including the results in the response.
* The ./app/models/mymodel.py will also invoke the model code.
* If a file other than ./app/models/mymodel.py is used, update references in ./app/model_handler.py.
* When these changes are pushed to the dev branch in GitHub (the origin) a workflow will build an image and push it to AWS ECR.


#### Adding the model code to the repository:

As an example, the below image shows Thermal Stability model code in ./app/models/tm_model_code.  A more generic folder name could be ./app/models/model_code, but the concept is the same.  Any resources that need to be in the docker image used by model gateway should be place somewhere in the ./app folder.  In the case of Thermal Stability the resources include the model code, and also the model data in ./app/models/tm_model_code/trained_models_06022023.  Note, that for many models the model data will be too big to put into the docker image and will therefor need to be access from some storage (s3, persistant volume claims) at run time.

<img src="./images/presentation_tm_code.jpeg" alt="Tm Code Directory" width="600">

### Step 5 – Test the new model’s code in codespaces

 

Open up codespaces and make sure you have the changes from Step 4
```
$ git branch  				# make sure you are on the dev branch
$ git checkout –b dev origin/dev 	# if you need to create dev branch in codespaces
$ git pull				# pull the changes from step 4
```

Build the new image locally in codespaces
```
$ make build
$ make up
```

Press the "Open in Browser” button.

<img src="./images/presentation_open_browser.jpeg" alt="Open Browser" width="1000">

Press “Try it out”

<img src="./images/presentation_try_it_out.jpeg" alt="Try it out" width="1000">


Copy and paste valid input data into the interface, then press “Execute”.  The below input data is base 64 encoded data for Thermal Stability.  Different models will have different input data requirements.

```
PnRlc3Rfb25seVNFUV9MQwpESVFNVFFTUFNTTFNBU1ZHRFJWVElUQ0xJTExZSUhTQUxBV1lRUUtQR0tBUEtMTElZSEFTWVIKWVRHVlBTUkZTR1NHU0dUREZURlRJU1NMUVBFRElBVFlZQ1FRUllTTFdSVEZHUUdUTElMTFkKPnRlc3Rfb25seVNFUV9IQwpRVlFMVlFTR0FFVktLUEdBU1ZLVlNDS0xJTExZRlRTWVlNSFdWUlFBUEdRR0xFV01HRUlIUEZHRwpSVE5ZTkVLRktTUlZUTVRSRFRTVFNUVllNRUxTU0xSU0VEVEFWWVlDQVJFUlBMWUFTRExXR1FHClRUVlRWU1NTUlNMSUxMWQoK
```

<img src="./images/presentation_enter_input.jpeg" alt="Enter Input" width="1000">

The details of the request and the results are in the “Responses” section of the web page.

<img src="./images/presentation_response.jpeg" alt="Response" width="1000">

For this demonstration we used the older method of encoding input and output in base64.  Nathan Morin has informed me that is no longer needed.  However below are examples how to decode base64 at the command line (Mac OS).

 The input decoded

```
echo PnRlc3Rfb25seVNFUV9MQwpESVFNVFFTUFNTTFNBU1ZHRFJWVElUQ0xJTExZSUhTQUxBV1lRUUtQR0tBUEtMTElZSEFTWVIKWVRHVlBTUkZTR1NHU0dUREZURlRJU1NMUVBFRElBVFlZQ1FRUllTTFdSVEZHUUdUTElMTFkKPnRlc3Rfb25seVNFUV9IQwpRVlFMVlFTR0FFVktLUEdBU1ZLVlNDS0xJTExZRlRTWVlNSFdWUlFBUEdRR0xFV01HRUlIUEZHRwpSVE5ZTkVLRktTUlZUTVRSRFRTVFNUVllNRUxTU0xSU0VEVEFWWVlDQVJFUlBMWUFTRExXR1FHClRUVlRWU1NTUlNMSUxMWQoK | base64 -d
```

result of above command
```
>test_onlySEQ_LC
DIQMTQSPSSLSASVGDRVTITCLILLYIHSALAWYQQKPGKAPKLLIYHASYR
YTGVPSRFSGSGSGTDFTFTISSLQPEDIATYYCQQRYSLWRTFGQGTLILLY
>test_onlySEQ_HC
QVQLVQSGAEVKKPGASVKVSCKLILLYFTSYYMHWVRQAPGQGLEWMGEIHPFGG
RTNYNEKFKSRVTMTRDTSTSTVYMELSSLRSEDTAVYYCARERPLYASDLWGQG
TTVTVSSSRSLILLY
```

the output decoded
```
$ echo "c2VxX2lkLG1vZGVsX21scDFfMF9UbS5ja3B0LG1vZGVsX21scDFfMV9UbS5ja3B0LG1vZGVsX21scDFfMl9UbS5ja3B0LG1vZGVsX21scDFfM19UbS5ja3B0LG1vZGVsX21scDFfNF9UbS5ja3B0LG1vZGVsX21scDFfNV9UbS5ja3B0LG1vZGVsX21scDFfNl9UbS5ja3B0LG1vZGVsX21scDFfN19UbS5ja3B0LG1vZGVsX21scDFfOF9UbS5ja3B0LG1vZGVsX21scDFfOV9UbS5ja3B0LFRtX3ByZWRfbWVhbixUbV9wcmVkX3N0ZAp0ZXN0X29ubHlTRVEsMTMuODczMTI4LDE2LjA0OTg1NiwxMy40NjgyMDEsMTIuNTg3MDU3LDExLjUxMjY2NiwxMy44OTQyNzMsMTMuOTE0OTQyLDEzLjA0NjIyOCwxMC4zNTkwMTYsMTEuNjU3NTIxLDEzLjAzNjI4OCwxLjYwMDk5NzIK" | base64 –d
```
result of above command
```
seq_id,model_mlp1_0_Tm.ckpt,model_mlp1_1_Tm.ckpt,model_mlp1_2_Tm.ckpt,model_mlp1_3_Tm.ckpt,model_mlp1_4_Tm.ckpt,model_mlp1_5_Tm.ckpt,model_mlp1_6_Tm.ckpt,model_mlp1_7_Tm.ckpt,model_mlp1_8_Tm.ckpt,model_mlp1_9_Tm.ckpt,Tm_pred_mean,Tm_pred_std

test_onlySEQ,13.873128,16.049856,13.468201,12.587057,11.512666,13.894273,13.914942,13.046228,10.359016,11.657521,13.036288,1.6009972
```

### Step 6 - Push new code to the new repo’s main branch to trigger the GitHub action to push the docker image to AWS ECR.

Summary:
* Push code changes to Main
* The GitHub Actions Workflow “build” will start.

The repo from the template has a GitHub Actions workflow:

https://github.com/EliLillyCo/lrl-model-gateway-model-template/blob/main/.github/workflows/build.yaml

<img src="./images/presentation_workflow.jpeg" alt="Workflow" width="1000">

When changes are pushed to the main branch the workflow is triggered, and it builds the model’s docker image and pushes it to AWS ECR so the model gateway can access it. 

<img src="./images/presentation_github_actions.jpeg" alt="GitHub Actions" width="1000">

At the very bottom of the “Build and push docker images” is the docker image name and tag.  The tag is the sha of the commit to the main branch.  This workflow uses 2 tags “sha-1234567” and “prod-sha-1234567"

<img src="./images/presentation_build.jpeg" alt="Build" width="1000">

### Step 7 - In Codespaces use the “make generate_templates” command to create the Kubernetes config file.

This step is intended to use the values in [chart/values.yaml](https://github.com/EliLillyCo/lrl-model-gateway-model-template/blob/main/chart/values.yaml) - but this feature does not seem to be working, so we will change the model names manually once the template is created.

```
make generate_templates
```

<img src="./images/presentation_generate_templates.jpeg" alt="make generate_templates" width="1000">

### Step 8 - Add the new Kubernetes config file to the CATS repo and contact the Model Gateway superusers (Nathan Morin, Allen Wu) to grant model owner rights.  The superusers will add one of the AD groups (distribution groups) of the model owner.

Summary:
* Add Kubernetes configuration file from step 7 to the CATS repository
* Submit a Pull Request to push config file to main branch.
* Contact Model Gateway superusers to grant you model owner rights.
* Add default version via the Model Gateway user interface: https://md3-models-d.apps.lrl.lilly.com/owner 
* Grant user permissions (reader) via the Model Gateway User Interface: https://md3-models-d.apps.lrl.lilly.com/owner

<img src="./images/presentation_config_file.jpeg" alt="Config File in CATS repo" width="1000">

<br>
After the Pull Request is approved and merged, contact Model Gateway superusers (Nathan Morin, Allen Wu) to edit security for the new model.  You will need to tell them which AD group to use (Entra Group/Distribution Group). They will edit the model owner's security group.

After you are the model owner, you can edit the model owner group (rights to update the owner and reader group) and edit the model reader group (membership of the reader group allows users to call the api and run the model).  Go to the model gateway UI to see the new model and edit reader group: https://md3-models-d.apps.lrl.lilly.com/
* Click "Owner" on the left to see the models you "own"
* Then, on the right under "Actions" edit the default version.
* Also under "Actions" you can Update Access to allow other AD groups (Entra Groups/Distribution Groups) to own and run the model.

The Model Gateway UI (https://md3-models-d.apps.lrl.lilly.com/) allows:
* The input of data and to call the model
* Update owner group and reader group permissions
* Update Default version
* Edit model descriptions and display name

<img src="./images/presentation_mg_ui1.jpeg" alt="Model Gateway UI" width="1000">

<img src="./images/presentation_mg_ui2.jpeg" alt="Update Permissions" width="1000">

### Step 9 – Test Model Gateway implementation.

Summary:
* Use swagger page to test: https://md3-models-d.apps.lrl.lilly.com/api/docs/index.html 
* Use the new Model Gateway UI: https://md3-models-d.apps.lrl.lilly.com

### Appendix:  

 

Code from https://github.com/EliLillyCo/lrl-model-gateway-demo4/blob/main/app/models/demo_mg_may2025.py 

 
```
from pydantic import BaseModel

from enum import Enum

import datetime

import random

import os

import base64

import shutil

 

######################################################

# Modify the following code to implement your model

# Can add multiple models by duplicating this file &

# Adding to the models list in model_handler.py

######################################################

 

 

####### Modify the following code to implement your model #######

MODEL_NAME = "demo_mg_may2025" # Name of your model, should be lowercase alphanumeric

MODEL_SHORT_DESCRIPTION = "Demo May 2025"

MODEL_LONG_DESCRIPTION = "Demo May 2025"

class ModelVersion(str, Enum):

"""

Version of your model that are allowed, can be any alphanumeric string values with "-"

"""

v1 = "v1"

 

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

"""Thermal Stability Model entrypoint function.

API Post request takes a fasta as an input file.

Return: Contents of csv results file. Named: {uploaded_file.fasta}_predicted_Tm.csv

"""

 

# Create a random name used for both input and output folders

# get the date and time (to a millionth of a second) and a random 4 digit number to make unique input and output folders

# a future enhancement is to use the tmp directory python libraries/functionality.

now = datetime.datetime.now()

formatted_date_time = now.strftime("%Y-%m-%d-%H-%M-%S-%f")

random_number = str(random.randint(1000000, 9999999))

random_folder = formatted_date_time + "_R" + random_number

 

# get the working directory and create the input and output folders

working_directory = os.getcwd()

 

# create variable with path to tm model code

tm_model_code_path = os.path.join(working_directory, "app","models","tm_model_code")

 

# create an output directory

output_path = os.path.join(working_directory, "output_" + random_folder)

if not os.path.exists(output_path):

os.makedirs(output_path)

 

# The model is in the code repository and included in the docker image.

model_location = os.path.join(tm_model_code_path, "trained_models_06022023")

 

# create an input directory

input_path = os.path.join(working_directory, "input_" + random_folder)

if not os.path.exists(input_path):

os.makedirs(input_path)

 

# set the name of the fasta file to process

fasta_file_to_process = "input.fasta"

 

# The assumption is that input (a dict type) has the value we need in subscript

base64_from_input = model_input.input_value_1

 

## If the validation string has been passed, return a valid response!

if base64_from_input == "CN1C=NC2=C1C(=O)N(C(=O)N2C)C":

# return Response(results=[

# Result(base64_result = "The CN1C=NC2=C1C(=O)N(C(=O)N2C)C validation sting has been received")

# ])

return Outputs(

output_value_1=base64_from_input + " is the caffine molecule", 

output_value_2=model_input.input_value_2 + 100

)

# create a path to the local input file

input_file_path = os.path.join(input_path, fasta_file_to_process)

 

# write the base64 data from the request to the local input file

if write_base64_to_file(base64_from_input, input_file_path):

print(f"{datetime.datetime.now()} : Base64 content successfully written to {input_file_path}.")

else:

print(f"{datetime.datetime.now()} : Error writing base64 content to {input_file_path}.")

 

# We are now ready to call inference.py and run the 'Thermal Stability' process.

# call syntax: python inference.py --code_location {working_directory} --model_location {working_directory+trained_models_06022023} --input_fasta {input_file_path} --output_dir {output_path}

#

# Note: An alternative is to import a models function and invoke it below, instead of running a command from python

#

cmd = f"python {os.path.join(tm_model_code_path, 'inference.py')} --code_location {tm_model_code_path} --model_location {model_location} --input_fasta {input_file_path} --output_dir {output_path}"

return_code = os.system(cmd)

if return_code != 0:

return {"ERROR mesage": f"inference.py return an error (non 0 code), return code = {return_code}.",

"message": f"Input data uploaded and saved to {input_file_path}.",

"Input folder": 'input_' + random_folder,

"Output folder": 'output_' + random_folder,

"Return code from inference.py": return_code}

 

csv_file = fasta_file_to_process + "_predicted_Tm.csv"

csv_file_path = os.path.join(output_path, csv_file) 

csv_file_data_base64 = read_file_to_base64(csv_file_path)

 

#

# The random input and output directories are no longer needed, so delete them

#

delete_folder(input_path)

delete_folder(output_path)

 

#

# return the results

#

# return Response(results=[

# Result(compound="Predicted TM csv data in base64", values={"val": csv_file_data_base64})

# ])

 

return Outputs(

output_value_1=csv_file_data_base64, 

output_value_2=model_input.input_value_2 + 100

)

 

 

def write_base64_to_file(base64_content, file_path):

try:

decoded_content = base64.b64decode(base64_content)

with open(file_path, 'wb') as file:

file.write(decoded_content)

return True

except Exception as e:

print(f"{datetime.datetime.now()} : Error writing to file: {e}")

return False

def read_file_to_base64(file_path):

try:

with open(file_path, 'rb') as file:

base64_content = base64.b64encode(file.read()).decode('utf-8')

return base64_content

except FileNotFoundError:

return None

 

def delete_folder(path):

if os.path.exists(path):

shutil.rmtree(path)

print(f"{datetime.datetime.now()} : Folder '{path}' and its contents have been deleted.")

else:

print(f"{datetime.datetime.now()} : Folder '{path}' does not exist.")

 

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
```





 

 