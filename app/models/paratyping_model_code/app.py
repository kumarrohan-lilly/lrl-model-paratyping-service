from common.databasewrap.dbcuser import DBCJobs, DBCLogging, Status
from src.apptypes import *

from pathlib import Path
import pandas as pd
from fastapi import FastAPI, HTTPException, status
import subprocess
import re
from importlib.machinery import SourceFileLoader
import os

env_modules_python = SourceFileLoader('env_modules_python', os.environ['MODULESHOME']+"/init/env_modules_python.py").load_module()
from env_modules_python import module
module("purge")
module("load", "cluster-setup")

jobber = DBCJobs()
logger = DBCLogging()