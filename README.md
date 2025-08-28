# Model Gateway Model Template Repo


## How to deploy model into Gateway


### Fork this repo into your own Github Repo

![Screenshot forking repo from github](./docs/images/fork_template.png)

Follow prerequisites for setting up your repo to use with CATS https://cats.lilly.com/guide/Prerequisites

### Modify & Run

Run the model container with ```make run```

To add new python libraries, add them to the ```requirements.txt```, run ```make build``` to update the docker image with the latest dependencies & if already running the model, run ```make down``` and ```make up``` to restart

To view your model interface, Add Port ```8080``` under Terminal -> Ports in VS Code & open the link shown in VS Code for this port.

![Example screenshot of model script](./docs/images/model_spec.png)

Select Try it out to run your model.

To update your model execution function, follow instructions in ```models/mymodel.py```.  Updates are automatically refreshed.

You should update ```mymodel.py``` to your model name (duplicating ```mymodel.py``` if multiple models should be served from this model provider).  You will also need to update the model list in ```model_handler.py``` when re-naming or adding new models in the models directory.


### Generate CATS Release Template (using HELM)

Modify your model provider name, this names the model deployment contained in this codebase.  Each model provider can have can have multiple models contained.

This can be modified in deployment override files in ```deployment``` directory.

```
make generate_templates
```

This will create a ```.generated/deployment``` directory containing the deployment manifest files which can then be copied into CATS Deployment.


Models should be deployed under ```md3-models-dev``` & ```md3-models-prd``` deployment namespaces in CATS.  To deploy add the model deploy files geneated under the following directories for dev/prd deployments respectively.

Dev: https://github.com/EliLillyCo/LRL_light_k8s_infra_apps/tree/main/projects/dev/md3-models-dev

Prd:  https://github.com/EliLillyCo/LRL_light_k8s_infra_apps/tree/main/projects/prd/md3-models-prd

For reference of implemenation, check out the repository : https://github.com/EliLillyCo/lrl-solubility-workshop

