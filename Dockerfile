# Start with the NVIDIA CUDA base image
FROM nvidia/cuda:12.2.0-base-ubuntu22.04

# Set ARGs for Artifactory credentials
ARG BIOLOGICA_RO_ARTIFACTORY_EMAIL
ARG BIOLOGICA_RO_ARTIFACTORY_TOKEN

ENV DEBIAN_FRONTEND=noninteractive

# Install Python 3.8 and other dependencies
RUN apt-get update && \
    apt-get install -y software-properties-common && \
    add-apt-repository ppa:deadsnakes/ppa && \
    apt-get update && \
    apt-get install -y python3.8 python3.8-venv python3.8-dev python3-pip git muscle hmmer && \
    if [ ! -e /usr/bin/python ]; then ln -s /usr/bin/python3.8 /usr/bin/python; fi && \
    if [ ! -e /usr/bin/pip ]; then ln -s /usr/bin/pip3 /usr/bin/pip; fi

RUN python3.8 -m pip install gunicorn

# Set up pip to use the Artifactory
RUN mkdir -p ~/.pip && \
    printf "[global]\nindex-url = https://pypi.org/simple\nextra-index-url = https://$BIOLOGICA_RO_ARTIFACTORY_EMAIL:$BIOLOGICA_RO_ARTIFACTORY_TOKEN@elilillyco.jfrog.io/elilillyco/api/pypi/biologics-it-pypi-lc/simple" > ~/.pip/pip.conf

# Set up .netrc for Artifactory access
RUN echo "machine elilillyco.jfrog.io \n\
    login $BIOLOGICA_RO_ARTIFACTORY_EMAIL \n\
    password $BIOLOGICA_RO_ARTIFACTORY_TOKEN" > ~/.netrc

# Copy the requirements files
COPY ./artifactory_requirements.txt /artifactory_requirements.txt
COPY ./requirements.txt /requirements.txt

# Install Python packages
RUN python3.8 -m pip install --upgrade pip && \
    python3.8 -m pip install -r /artifactory_requirements.txt && \
    python3.8 -m pip install -r /requirements.txt


# Set the working directory
WORKDIR /api

# Copy the application code
COPY ./app /api/app


# Command to run the application
CMD [ "gunicorn", "app.main:app", "--bind", "0.0.0.0:8080", "--timeout", "3000", "-w", "1", "-k", "uvicorn.workers.UvicornWorker"]