# Checklist for new models - 2025

### Introduction

The [lrl-model-gateway-model-template](https://github.com/EliLillyCo/lrl-model-gateway-model-template) is a template repository to create repositories for new Model Gateway models. It was created by Nathan Morin and Harsh Khirwal in late 2024 / early 2025.  This document has information on how to use the template.

### Checklist for Implementing a Model using the template repository: lrl-model-gateway-model-template

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Obtain model code and plan implementation</b>

* Obtain access to the model Code. Ideally the model code author has the code in a GitHub repository.  

* Obtain access to the model data. 

* Plan how the model data will be accessed when implemented in the Model Gateway.

* Understand the computational resources required to run the model code.  Will the implementation in Model Gateway require GPUs?

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Fork the model template: lrl-model-gateway-model-template to a new repository</b>

* Fork the model template to the a new repository that will be the home for the model code, additional code needed to run in the model gateway, and GitHub workflows code.

* Optional: Before adding model code, create a GitHub codespaces to build (make build) and run (make up) the template code.

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Add Model Code and other needed changes to the new repository</b>

* Decide where in the new repository (which folder) the model code will be placed. A new folder within the ./app/models folder is a likely choice.

* Update the requirements.txt file (in the top folder) to include the dependencies the model code will need.

* The ./app/models/mymodel.py python script will be modified to manage input and output to/from Model Gateway processes.
    * Transformations of input data before executing the model code.
    * Transformations of model code results before including the results in the response.

* The ./app/models/mymodel.py will also invoke the model code.

* If a file other than ./app/models/mymodel.py is used, update references in ./app/model_handler.py.

* If needed update the Dockerfile to accomodate the building of the docker image for the model.

&nbsp;&nbsp;&nbsp;&nbsp;<b> [ ] In Codespaces, Test your updates to check that it can execute the model</b>

* “make build” to build a local docker image.

* “make up” to run the FastAPI application that provides FastAPI interface to the model code.

* An "Open Browser" button will appear to open a web page with the FastAPI interface.

* Try out the API call to submit input data and run the model.

* Verify that the returned results are as expected.

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Push your new code to the main branch of the new repository</b>

* Verify that the GitHub actions that builds the docker image is successful.

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] In Codespaces use “make generate_templates” to initiate the Kubernetes Config file.</b>

* run “make generate_templates” to create an initial version of Kubernetes yaml config file.

* The “make generate_templates” command will put config files in the ./.generated/deployment folder.  These files (one for dev, one for prd) will needed to have the model name updated. replace “my-model-provider” with your model name.  Best to only use lower case letters and dashes (“-”, not underscores) in model names.

* The default resources for the Kubernetes pod will likely need to be changed so enough resources are available to run the model and to load the docker containers.  The correct settings are likely determined during testing of the model in Model Gateway.

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Add the new config file to the CATS repo: https://github.com/EliLillyCo/LRL_light_k8s_infra_apps </b>

* For dev add config file to the projects/dev/md3-models-dev folder.  Adding can be done in the GitHub web interface and a new feature branch will be created for you.

* Create a Pull Request to push changes to the Main branch.

* You will need someone (likely a member of the [lrl-md3](https://github.com/orgs/EliLillyCo/teams/lrl-md3) GitHub team) to approve the Pull Request.

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Contact Model Gateway superusers to grant yourself as the model owner </b>

* you will need to supply the Model Gateway superusers with an appropriate [distribution group](https://idmportal.rf.lilly.com/IdentityManagement/aspx/groups/MyDLMemberships.aspx) (AD group) to which you are a member.  The access is actually granted to the distribution group.

* After you have access you will need to set the default version for the model in this UI:  https://md3-models-d.apps.lrl.lilly.com/owner .

&nbsp;&nbsp;&nbsp;&nbsp;<b>[ ] Test the model in Model Gateway </b>

