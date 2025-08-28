SHELL := /bin/bash
## =======================================
## LLM Playground
## =======================================	
## 
## - Local Development
## ‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾
-include .env
MAKEFLAGS += -j10

dev: 
	$(MAKE) build 
	$(MAKE) up 
	$(MAKE) setup_test
	$(MAKE) logs

setup_test: setup_test_local setup_test_docker

setup_test_local:
	docker exec api bash -c "cd /code && pip install -r ./test_requirements.txt"

setup_test_docker:
	pip install -r ./test_requirements.txt

test:
	docker exec api bash -c "cd /code && pytest --cov=app -vv --cov-report term-missing"

test_selected:
	docker exec api bash -c "cd /code && pytest -s --cov=app -vv -k $(select)"

test_changed:
	docker exec api bash -c "cd /code && pytest -s --testmon -vv 2>&1"

build: install_local build_docker

install_local:
	pip install -r ./requirements.txt

build_docker: build_docker_api

build_docker_api:
	docker build -t api:latest .

down:
	docker-compose down

up:
	docker-compose up -d

logs:	
	docker-compose logs -f

dump_logs:	
	docker-compose logs
sh:
	docker exec -it api bash

run:
	docker run --rm -it api:latest bash

DEPLOYMENT_DIR = ./deployment
generate_templates: $(DEPLOYMENT_DIR)/*
	rm -r .generated || true
	mkdir -p .generated/deployment
	for deployOverride in $^; do \
	export env=$$(echo "$$deployOverride" |  cut -d "." -f 2 ) && \
	export repo=$$(git remote get-url origin) && \
	echo "# Model Gateway Auto Generated Template" > .generated/$$deployOverride && \
	echo "# To change or see instructions for disaster recovery,admin,maintenance,etc. see $$repo" >> .generated/$$deployOverride && \
	helm template --namespace md3-models-$$env --debug -f $$deployOverride \
		--set latestGitTag="$$(git ls-remote $$repo "refs/tags/*" | awk '{ print $$2}' | grep -E '[0-9]'  | cut -d "/" -f 3 | sort -V | tail -1)" \
		 --set developRevision="$$(git ls-remote  $$repo develop | awk '{ print substr($$1,1,7) }')" \
		 --set mainRevision="$$(git ls-remote  $$repo main | awk '{ print substr($$1,1,7) }')" \
		 --set repo_name="$$(echo $$repo | sed 's/.*\///' | tr [A-Z] [a-z] )" \
		 ./chart/ \
		>> .generated/$$deployOverride \
	;done