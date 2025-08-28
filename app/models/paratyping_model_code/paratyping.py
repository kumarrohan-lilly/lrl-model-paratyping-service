# NOTE many of these implementations could be better, porting code resulted in some strange datastructures

import json
import os
import warnings
import requests
import torch
import boto3
import logging

import pandas as pd
import numpy as np
import networkx as nx

from typing import Dict, Any, Tuple, List, Optional
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path

from transformers import BertTokenizer, Trainer, BertModel
from scipy.spatial.distance import euclidean
from umap import UMAP
from sklearn.manifold import TSNE
from cdlib import algorithms

from app.models.paratyping_model_code.customtokenclass import CustomizedTokenClassification
from app.models.paratyping_model_code.utils import Iterator, ParatoperDataset, CDRColumns, CDRProbColumns
import anarci
from biologica_analysis.anarci_api_helpers import seq_record_deserializer
from biologica_analysis.anarci_cdr_finder import AnarciCDRFinder
from biologica_analysis.anarci_helpers import FrameworkDefinitionScheme

s3_client = boto3.client('s3', region_name='us-east-2')
prefix = 'data/models/checkpoint-6055/'
bucket_name = 'lly-light-prod'

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(lineno)s - %(message)s')
logger = logging.getLogger(__name__)


BASE_DIR = os.path.dirname(os.path.realpath(__file__))
PARENT_DIR = os.path.dirname(BASE_DIR)
CHECKPOINT_DIR = PARENT_DIR
target_directory = os.path.join(CHECKPOINT_DIR, 'checkpoint-6055')

logger.info(f"target_directory: {target_directory}")



class Paratyping(object):

    def download_s3_folder(bucket_name, prefix, target_directory):
        # Check if the target directory already exists
        if os.path.exists(target_directory):
            logger.info(f"The directory '{target_directory}' already exists. Skipping download.")
            return  # Early return if the directory exists

        # Ensure the target directory exists
        os.makedirs(target_directory, exist_ok=True)

        paginator = s3_client.get_paginator('list_objects_v2')
        operation_parameters = {'Bucket': bucket_name, 'Prefix': prefix}
        page_iterator = paginator.paginate(**operation_parameters)
        
        for page in page_iterator:
            if "Contents" in page:
                for obj in page["Contents"]:
                    key = obj['Key']
                    # Remove the prefix from the key to get the relative path
                    relative_path = key[len(prefix):]
                    if not relative_path:  # Skip if it's just the directory itself
                        continue
                    
                    # Construct the local file path
                    local_file_path = os.path.join(target_directory, relative_path)
                    
                    # Create subdirectories if they don't exist
                    os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
                    
                    # Download the file from S3
                    s3_client.download_file(bucket_name, key, local_file_path)
                    logger.info(f"Downloaded {key} to {local_file_path}")


    # Example usage
    download_s3_folder(bucket_name, prefix, target_directory)

    # TODO: this line may be doing too many things at once
    CONFIG=json.load(open(Path(__file__).parent / "config.json"))
    CERT = Path(CONFIG['cert_file'])
    # ANARCI_URL = CONFIG['service_url']
    DEFAULT_MODEL = Path(CONFIG['model_path'])

    logger.info(f"DEFAULT_MODEL: {DEFAULT_MODEL}")


    def __init__(self, ahmad_model : Path = DEFAULT_MODEL) -> None:

        # print("GITHUB_CODESPACE_TOKEN", os.environ)

        # # if GITHUB_CODESPACE_TOKEN is set, we are in a codespace
        # if('GITHUB_CODESPACE_TOKEN' in os.environ and os.environ['GITHUB_CODESPACE_TOKEN'] != ''):
        #     print("Setting up proxy for codespace")
        #     os.environ['HTTPS_PROXY']= 'http://foo:bar@localhost:9000'
        # else:
        #     print("Setting up proxy for kubernetes environment")
        #     os.environ['HTTP_PROXY'] = 'http://c123456:mypassword@proxy.gtm.lilly.com:9000'
        #     os.environ['HTTPS_PROXY'] = 'http://c123456:mypassword@proxy.gtm.lilly.com:9000'

        ## ANNOTATION OPTIONS ##
        self.scheme = FrameworkDefinitionScheme.paratyping
        self.post_annotated_columns = ['pdb', 'heavy', 'light'] + CDRColumns.HEAVY + CDRColumns.LIGHT
        self.post_processed_columns = self.post_annotated_columns + CDRProbColumns.HEAVY + CDRProbColumns.LIGHT
        self.encoding_keys = ['input_ids', 'token_type_ids', 'attention_mask']
        self.anarci_groupings = {
            'Heavy': [
                {'name': 'cdrh1', 'start_column': '24', 'end_column': '34', 'remove_gaps': True},
                {'name': 'cdrh2', 'start_column': '50', 'end_column': '58', 'remove_gaps': True},
                {'name': 'cdrh3', 'start_column': '93', 'end_column': '104', 'remove_gaps': True},
                {'name': 'heavy', 'start_column': '1', 'end_column': '113', 'remove_gaps': True}
            ],
            'Light': [
                {'name': 'cdrl1', 'start_column': '22', 'end_column': '36', 'remove_gaps': True},
                {'name': 'cdrl2', 'start_column': '48', 'end_column': '58', 'remove_gaps': True},
                {'name': 'cdrl3', 'start_column': '87', 'end_column': '99', 'remove_gaps': True},
                {'name': 'light', 'start_column': '1', 'end_column': '107', 'remove_gaps': True}
            ]
        }

        logger.info(f"self.scheme: {self.scheme}")
        logger.info(f"ahmad_model: {ahmad_model}")

        self.ahmad_model = Trainer(CustomizedTokenClassification.from_pretrained(str(ahmad_model), num_labels=2))
        self.emb_model = BertModel.from_pretrained("Rostlab/prot_bert", cache_dir=ahmad_model / "cache")
        self.tokenizer = BertTokenizer.from_pretrained("Rostlab/prot_bert", do_lower_case=False, cache_dir=ahmad_model / "cache")

        logger.info(f"self.ahmad_model: {self.ahmad_model}")

        if torch.cuda.is_available():
            logger.info("CUDA is available")
            self.emb_model.cuda()

    def submit(self, fasta_dict : Dict[str, str], directory : Optional[Path] = None) -> pd.DataFrame:
        return self.__call__(fasta_dict, directory)

    def __call__(self, fasta_dict : Dict[str, str], directory : Optional[Path] = None) -> pd.DataFrame:
        
        logger.info("inside call")
        combined_df = self.annotate_single_iteration(fasta_dict)[0]
        logger.info('finished annotating')

        predicted_df = self.predict(combined_df)
        logger.info('finished predicting')

        fingerprint_df = self.generate_fingerprints(predicted_df)
        logger.info('finished fingerprinting')

        fingerprint_only_df = fingerprint_df.set_index('pdb')
        logger.info(f'finished setting index, {fingerprint_only_df}')

        # now it is time to merge
        return_df = pd.merge(combined_df, fingerprint_only_df, how='left', on='pdb')

        return return_df

    def annotate_single_iteration(self, fasta_dict : Dict[str, str]) -> Tuple[pd.DataFrame, List[str]]:
        # the annotate_single_iteration method avoids the issue where the failure of the AanrciCDRFinder call
        # to return regions cause "fasta_dict.items" and anarci_output to be out of sync when iterating over
        # multiple items.  by using a single iteration, the output can be checked and the regions set apropriately.

        output = defaultdict(lambda: [None] * 8)

        for name, seq in fasta_dict.items():
            anarci_output = (AnarciCDRFinder().find(
                seq_record_deserializer([{"id": name, "seq": seq}]),
                framework_definition_scheme=self.scheme
            ))

            record_found = False
            for record in anarci_output:
                record_found = True
                F1 = record.annotations['F1']
                CDR1 = record.annotations['CDR1']
                F2 = record.annotations['F2']
                CDR2 = record.annotations['CDR2']
                F3 = record.annotations['F3']
                CDR3 = record.annotations['CDR3']
                F4 = record.annotations['F4']
                full_sequence = record.annotations['F1'] + \
                                record.annotations['CDR1'] + \
                                record.annotations['F2'] + \
                                record.annotations['CDR2'] + \
                                record.annotations['F3'] + \
                                record.annotations['CDR3'] + \
                                record.annotations['F4']
                
            if len(full_sequence) == 0:
                logger.info(f"Potential missing data in anarci_output. name: {name}, record: {record}")
                
            if record_found:
                full_sequence = F1 + CDR1 + F2 + CDR2 + F3 + CDR3 + F4
            else:
                full_sequence = seq
                F1 = ''
                CDR1 = ''
                F2 = ''
                CDR2 = ''
                F3 = ''
                CDR3 = ''
                F4 = ''

            if name.endswith('_HC'):
                pdb = name.replace('_HC', '')
                output[pdb][0] = full_sequence
                output[pdb][2] = CDR1
                output[pdb][3] = CDR2
                output[pdb][4] = CDR3
            elif name.endswith('_LC'):
                pdb = name.replace('_LC', '')
                output[pdb][1] = full_sequence
                output[pdb][5] = CDR1
                output[pdb][6] = CDR2
                output[pdb][7] = CDR3
            else:
                raise ValueError(f"Invalid fasta name {name}, must end with _HC or _LC")
            
            if not record_found:
                logger.info(f"anarci record not found! name: {name}, seq: {seq}, CDR1: {CDR1}, CDR2: {CDR2}, CDR3: {CDR3} ")

        # logger.info(f"output: {output}")
        df = pd.DataFrame.from_dict(output, orient='index', columns=['heavy', 'light', 'cdrh1', 'cdrh2', 'cdrh3', 'cdrl1', 'cdrl2', 'cdrl3'])
        df.index.name = 'pdb'
        df.reset_index(inplace=True)

        # print whole df in terminal
        pd.set_option('display.max_rows', None)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', None)

        # logger.info(f"dataframe: {df}")

        return df, []

    def annotate(self, fasta_dict : Dict[str, str]) -> Tuple[pd.DataFrame, List[str]]:

        anarci_output = (AnarciCDRFinder().find(
            seq_record_deserializer([{"id": name, "seq": seq} for name, seq in fasta_dict.items()]),
            framework_definition_scheme=self.scheme
        ))
        # logger.info(f"fasta_dict: {fasta_dict}")
        output = defaultdict(lambda: [None] * 8)
        for name, record in zip(fasta_dict.keys(), anarci_output):
            
            full_sequence = record.annotations['F1'] + \
                                record.annotations['CDR1'] + \
                                record.annotations['F2'] + \
                                record.annotations['CDR2'] + \
                                record.annotations['F3'] + \
                                record.annotations['CDR3'] + \
                                record.annotations['F4']

            if len(full_sequence) == 0:
                logger.info(f"Potential missing data in anarci_output. name: {name}, record: {record}")
            
            if name.endswith('_HC'):
                pdb = name.replace('_HC', '')
                output[pdb][0] = full_sequence
                output[pdb][2] = record.annotations['CDR1']
                output[pdb][3] = record.annotations['CDR2']
                output[pdb][4] = record.annotations['CDR3']
            elif name.endswith('_LC'):
                pdb = name.replace('_LC', '')
                output[pdb][1] = full_sequence
                output[pdb][5] = record.annotations['CDR1']
                output[pdb][6] = record.annotations['CDR2']
                output[pdb][7] = record.annotations['CDR3']
            else:
                raise ValueError(f"Invalid fasta name {name}, must end with _HC or _LC")
        
        # logger.info(f"output: {output}")
        df = pd.DataFrame.from_dict(output, orient='index', columns=['heavy', 'light', 'cdrh1', 'cdrh2', 'cdrh3', 'cdrl1', 'cdrl2', 'cdrl3'])
        df.index.name = 'pdb'
        df.reset_index(inplace=True)
        
        # print whole df in terminal
        pd.set_option('display.max_rows', None)
        pd.set_option('display.max_columns', None)
        pd.set_option('display.width', None)
        pd.set_option('display.max_colwidth', None)

        # logger.info(f"dataframe: {df}")
        
        return df, []
            # serialized_dict = {
            #     # 'annotations': dict(record.annotations),
            #     'chothia_annotations': record.annotations['chothia'],
            #     'species_gene_hits': record.annotations['species_gene_hits'],
            #     'alignment_details': record.annotations['alignment_details'],
            #     'F1': record.annotations['F1'],
            #     'CDR1': record.annotations['CDR1'],
            #     'F2': record.annotations['F2'],
            #     'CDR2': record.annotations['CDR2'],
            #     'F3': record.annotations['F3'],
            #     'CDR3': record.annotations['CDR3'],
            #     'F4': record.annotations['F4'],                
            # }
            # output.append(serialized_dict)
        
        print("output", output)
        
        convertible_output_dict = {
            'species': None,
            'scheme': 'chothia',
            'heavy': {
                'columns': ['Id', 'domain_no', 'hmm_species', 'chain_type', 'e-value', 'score', 'seqstart_index', 'seqend_index', 'identity_species', 'v_gene', 'v_identity', 'j_gene', 'j_identity'] + [str(i) for i in range(1, 114)] + ['cdrh1', 'cdrh2', 'cdrh3', 'heavy'],
                'index': [0],
                'data': [['564453_HC', 1, 'human', 'H', 5.6e-60, 192.2, 0, 118, 'human', 'IGHV1-46*01', 0.97, 'IGHJ4*01', 0.93] + list('QVQLVQSGAEVKKPGASVKVSCKASGYTFTYYYIHWVRQAPGQGLEWMGIINPSGGSTRYAQKFQGRVTMTRDTSTSTVYMELSSLRSEDTAVYYCARDRDTAMALDYWGQGTLVTVSS') + ['ASGYTFTYYYI', 'IINPSGGSTR', 'ARDRDTAMALDYWG', 'QVQLVQSGAEVKKPGASVKVSCKASGYTFTYYYIHWVRQAPGQGLEWMGIINPSGGSTRYAQKFQGRVTMTRDTSTSTVYMELSSLRSEDTAVYYCARDRDTAMALDYWGQGTLVTVSS']]
            },
            'light': {
                'columns': ['Id', 'domain_no', 'hmm_species', 'chain_type', 'e-value', 'score', 'seqstart_index', 'seqend_index', 'identity_species', 'v_gene', 'v_identity', 'j_gene', 'j_identity'] + [str(i) for i in range(1, 108)] + ['cdrl1', 'cdrl2', 'cdrl3', 'light'],
                'index': [0],
                'data': [['564453_LC', 1, 'human', 'K', 4.5e-59, 189.1, 0, 106, 'human', 'IGKV1-27*01', 0.98, 'IGKJ3*01', 1.0] + list('DIQMTQSPSSLSASVGDRVTITCRASQGISNSLAWYQQKPGKVPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQNYNSAPFTFGPGTKVDIK') + ['TCRASQGISNSLAWY', 'IYAASTLQSGV', 'YCQNYNSAPFTFG', 'DIQMTQSPSSLSASVGDRVTITCRASQGISNSLAWYQQKPGKVPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQNYNSAPFTFGPGTKVDIK']]
            },
            'missing': []
        }
        
        
        
        # print("type anarci", type(anarci_output))
        # print("anarci_output", anarci_output)
        
        # # convert anarci_output to json 
        # anaraci_output_json = json.loads(anarci_output.to_json())

        print("anaraci_output", anarci_output)
        # print("anarci_output_json", anaraci_output_json)
        # print("inside annotate")
        # payload = self.__build_payload_anarci(fasta_dict)


        # print("payload", payload)
        # print("self.ANA")

        # response = requests.post(self.ANARCI_URL, json=payload, verify=False)
        # print("response", response)
        # # print("response", response.json())
        # response.raise_for_status()

        # aligned_info = response.json()
        # heavy_df = pd.read_json(json.dumps(aligned_info['heavy']), orient='split')
        # light_df = pd.read_json(json.dumps(aligned_info['light']), orient='split')
        # missing = aligned_info['missing']

        # print("heavy_df", heavy_df)
        # print("light_df", light_df)

        # if "Id" not in heavy_df.columns or "Id" not in light_df.columns:
        #     raise KeyError(f"Annotation failed for all heavy and light chain pairs")

        # new_heavy_df: pd.DataFrame = heavy_df.rename(columns={'Id': 'pdb'})
        # new_heavy_df['pdb'] = [pdb[0] for pdb in new_heavy_df.pdb.str.rsplit('_')]
        # new_light_df: pd.DataFrame = light_df.rename(columns={'Id': 'pdb'})
        # new_light_df['pdb'] = [pdb[0] for pdb in new_light_df.pdb.str.rsplit('_')]

        # combined_df = new_heavy_df.merge(new_light_df, on='pdb', how='left')
        # # Filter and order columns
        # combined_df = combined_df[self.post_annotated_columns]

        # for name in missing:
        #     warnings.warn(f"{__class__.__name__} :: __call__ : sequence {name} was unable to be annotated, dropping now")

        # return combined_df, missing
    
    # NOTE each character in the sequence must be seperated by a space
    # NOTE this should be called after annotating
    def predict(self, combined_df : pd.DataFrame) -> pd.DataFrame:

        clean_df = combined_df.replace('', np.nan)

        missing_columns = set(self.post_annotated_columns) - set(clean_df.columns)

        # TODO: put these checks in a function to do that
        if len(missing_columns) != 0 or len(self.post_annotated_columns) != len(clean_df.columns):
            raise KeyError(f"{__class__.__name__} :: predict : unable to find all required columns, missing {missing_columns}")

        for row in clean_df[clean_df.isna().any(axis=1)].itertuples():
            warnings.warn(f"{__class__.__name__} :: predict : found nan value in row for sequence {row.pdb}, dropping row")

        clean_df.dropna(how='any', inplace=True)
        clean_df.reset_index(inplace=True)

        sequences = self.__prepare_dset(clean_df)

        encodings : dict = self.tokenizer(sequences, padding=True)

        missing_keys = set(self.encoding_keys) - set(encodings.keys())

        if len(missing_keys) != 0 or len(self.encoding_keys) != len(encodings.keys()):
            raise KeyError(f"{__class__.__name__} :: predict : unable to find all required encoding keys, missing {missing_keys}")

        labels = self.__create_labels(clean_df, encodings['input_ids'])

        dset = ParatoperDataset(encodings, labels)

        predictions, *_ = self.ahmad_model.predict(dset) # NOTE: *_ just unpacks rest into an unused variable

        softmax = torch.nn.functional.softmax(torch.tensor(predictions),dim=-1).numpy()

        return self.__create_pred_out_frame(clean_df, softmax, labels).drop(columns='index')

    def generate_fingerprints(self, processed_df : pd.DataFrame) -> pd.DataFrame:

        return_embeddings = dict()

        missing_columns = set(self.post_processed_columns) - set(processed_df.columns)
        if len(missing_columns) != 0 or len(self.post_processed_columns) != len(processed_df.columns):
            raise KeyError(f"{__class__.__name__} :: generate_fingerprints : unable to find all required columns, missing {missing_columns}")

        for row in processed_df[processed_df.isna().any(axis=1)].itertuples():
            warnings.warn(f"{__class__.__name__} :: generate_fingerprints : found nan value in row for sequence {row.pdb}, dropping row")

        duplicates_bool = processed_df.duplicated(subset=['heavy', 'light']) 
        if any(duplicates_bool):
            warnings.warn(f"{__class__.__name__} :: generate_fingerprints : found duplicate heavy chain and light chain, dropping duplicate rows {processed_df['pdb'][duplicates_bool]}")

        for (_, row) in processed_df.iterrows():
            embeddings_h = self.__get_embeddings(row, CDRColumns.HEAVY)
            embeddings_l = self.__get_embeddings(row, CDRColumns.LIGHT)
            concat_embedding = np.concatenate([embeddings_h, embeddings_l], axis=-1)[0]
            return_embeddings[row['pdb']] = concat_embedding

        return_df = pd.DataFrame.from_dict(return_embeddings, orient='index').reset_index() # orients the dictionary as rows with columns ['pdb', ... all the fps]
        return_df.to_csv('test.csv', index=False)
        return_df.columns = ['pdb'] + [str(col) for col in range(0, 2048)] # fingerprints will just be called columns 0, 1, 2, 3, etc
        return return_df

    # NOTE: fingerprint_only_df needs to be indexed by pdb name
    def bin_fingerprints(self, fingerprint_only_df : pd.DataFrame) -> pd.DataFrame:
        missing_columns = set([str(feature) for feature in range(0, 2048)]) - set(fingerprint_only_df.columns)
        if len(missing_columns) != 0 or 2048 != len(fingerprint_only_df.columns):
            raise KeyError(f"{__class__.__name__} :: bin_fingerprints : unable to find all required columns, missing {missing_columns}")

        for row in fingerprint_only_df[fingerprint_only_df.isna().any(axis=1)].itertuples():
            warnings.warn(f"{__class__.__name__} :: bin_fingerprints : found nan value in row for sequence {row.pdb}, dropping row")

        pairs = combinations(fingerprint_only_df.index, 2)

        network_graph = nx.Graph()

        for pair in pairs:
            name1 = pair[0]
            name2 = pair[1]

            fp1 = fingerprint_only_df.loc[name1, :]
            fp2 = fingerprint_only_df.loc[name2, :]

            if not network_graph.has_node(name1):
                network_graph.add_node(name1)
            if not network_graph.has_node(name2):
                network_graph.add_node(name2)
            if euclidean(fp1, fp2) <=1:
                network_graph.add_edge(name1,name2)

        com = algorithms.walktrap(network_graph)
        # NOTE using list comprehension for a one line loop, this will always return 1 element, probably a better way to do this
        comdict = {pdb:[index for (index, community) in enumerate(com.communities) if pdb in community][0] for pdb in fingerprint_only_df.index}

        return_dict = defaultdict(list)

        reducer = UMAP()
        umap_embs = reducer.fit_transform(fingerprint_only_df.values)

        names = list(fingerprint_only_df.index)
        for name, umap_emb in zip(names, umap_embs):
            return_dict['pdb'].append(name)
            return_dict['X'].append(umap_emb[0])
            return_dict['Y'].append(umap_emb[1])
            return_dict['bin'].append(comdict[name])

        return pd.DataFrame(return_dict)

    # NOTE: fingerprint_only_df needs to be indexed by pdb name
    def gen_distmap(self, fingerprint_only_df : pd.DataFrame) -> pd.DataFrame:

        missing_columns = set([str(feature) for feature in range(0, 2048)]) - set(fingerprint_only_df.columns)
        if len(missing_columns) != 0 or 2048 != len(fingerprint_only_df.columns):
            raise KeyError(f"{__class__.__name__} :: gen_distmap : unable to find all required columns, missing {missing_columns}")

        for row in fingerprint_only_df[fingerprint_only_df.isna().any(axis=1)].itertuples():
            warnings.warn(f"{__class__.__name__} :: gen_distmap : found nan value in row for sequence {row.pdb}, dropping row")

        dist_dict = {pdb_tuple: euclidean(fingerprint_only_df.loc[pdb_tuple[0], :], fingerprint_only_df.loc[pdb_tuple[1], :]) for pdb_tuple in product(fingerprint_only_df.index, fingerprint_only_df.index)}

        distance_frame =(pd.Series(list(dist_dict.values()), pd.MultiIndex.from_tuples(dist_dict.keys()))
            .unstack()
            .reindex(fingerprint_only_df.index)
            .reindex(fingerprint_only_df.index, axis=1)
        )

        return distance_frame.reset_index()

    # NOTE: type was pretty gnarly can be inferred above
    def __build_payload_anarci(self, fasta_dict : Dict[str, str]) -> Dict[str, Any]:
        fasta_text = "\n".join([">" + str(name) + "\n" + str(seq) for name, seq in fasta_dict.items()])
        # Note that the service expects strings as column labels
        payload = {
            'scheme': self.scheme,
            'fasta_text': fasta_text,
            'heavy_groupings': self.anarci_groupings['Heavy'],
            'light_groupings': self.anarci_groupings['Light']
        }

        return payload
    
    # NOTE should only be used after dropping all NaN columns
    def __prepare_dset(self, clean_df : pd.DataFrame) -> List[str]: # list of the heavy chains and the light chains

        sequences = pd.concat([clean_df['heavy'], clean_df['light']], axis=0)
        return_seqs = [" ".join(seq) for seq in sequences]

        return (return_seqs)
    
    # NOTE to ensure there are no NaN values and missing columns this must come after those operations
    # NOTE modifys labels iter to increment subsequently modifying labels in place
    def __get_labels(self, annotated_frame : pd.DataFrame, cdr_columns : CDRColumns, label_iter : Iterator) -> None:
        seq_col = 'light'
        if cdr_columns == CDRColumns.HEAVY:
            seq_col = 'heavy'
        
        for (_, series) in annotated_frame.iterrows():
            label = label_iter.current
            for (_, cdr) in series[cdr_columns].items():
                start_indice = series[seq_col].find(cdr)
                if start_indice < 0:
                    raise AssertionError(f"{__class__.__name__} :: __get_labels : failed to find cdr {cdr} in sequence {series[seq_col]}, something horrible occurred")

                # NOTE the plus one is there because of a start token at the beginning of the string
                label[start_indice + 1:start_indice + 1 + len(cdr)] = np.zeros(len(cdr), dtype='int64')
                
            next(label_iter)
    
    # NOTE this assumes that the list in the numerator is in the orientation 1,2,3 for the cdrs which I think is fair
    def __assemble_out_df_by_chain(self, annotated_frame : pd.DataFrame, cdr_columns : CDRColumns, probability_iter : Iterator) -> pd.DataFrame:
        new_columns_dict = defaultdict(list)
        
        prob_columns = CDRProbColumns.LIGHT
        if cdr_columns == CDRColumns.HEAVY:
            prob_columns = CDRProbColumns.HEAVY

        for (_, series) in annotated_frame.iterrows():
            last_index = 0
            cdr_probs = probability_iter.current

            for cdr_column, prob_column in zip(cdr_columns, prob_columns):
                cdr_prob_values = cdr_probs[last_index:last_index + len(series[cdr_column])]
                cdr_prob_values = [f'{value:.2f}' for value in cdr_prob_values]
                new_columns_dict[str(prob_column)].append(" ".join(cdr_prob_values))
                last_index+=len(series[cdr_column])

            next(probability_iter)
        return pd.DataFrame(new_columns_dict)


    def __create_labels(self, clean_df : pd.DataFrame, input_ids : List[List[int]]):

        labels = list()
        for input_id in input_ids:
            labels.append(np.ones((len(input_id)), dtype=int) * -100)

        label_iter = Iterator(iter(labels))
        next(label_iter) # load the first item
        self.__get_labels(clean_df, CDRColumns.HEAVY, label_iter)
        self.__get_labels(clean_df, CDRColumns.LIGHT, label_iter)

        return labels

    # NOTE assumes that every heavy chain has a light chain which is a fair assumption (after drop nan)
    def __create_pred_out_frame(self, annotated_frame : pd.DataFrame, softmax : List[List[float]], labels) -> pd.DataFrame:

        probabilities = softmax[..., 1]
        cdr_indices = [np.where(np.array(label) != -100)[0] for label in labels]
        cdr_prob_values = [prob[seq_cdr_indices] for prob, seq_cdr_indices in zip(probabilities, cdr_indices)]

        probability_iter = Iterator(iter(cdr_prob_values))
        next(probability_iter)
        heavy_df = self.__assemble_out_df_by_chain(annotated_frame, CDRColumns.HEAVY, probability_iter)
        light_df = self.__assemble_out_df_by_chain(annotated_frame, CDRColumns.LIGHT, probability_iter)

        return pd.concat([annotated_frame, heavy_df, light_df], axis=1)

    # NOTE will overwrite file if it can
    def __save_csv_if_necessary(self, frame : pd.DataFrame, name : str, directory : Optional[Path] = None) -> None:
        if directory != None:
            if not directory.is_dir():
                raise NotADirectoryError(f'{__class__.__name__} :: __save_csv_if_necessary : unable to save csv, path {directory} is not a directory')
            if not os.access(directory, os.W_OK):
                raise FileNotFoundError(f'{__class__.__name__} :: __save_csv_if_necessary : unable to save csv, path {directory} is not writeable')
            frame.to_csv(directory / name, index=False)

    def __cdr_indice_finder(self, seq : str, cdr : str) -> List[int]:
        
        first_indice = seq.find(cdr)
        if first_indice < 0:
            raise AssertionError(f"{__class__.__name__} :: generate_fingerprints : failed to find cdr {cdr} in sequence {seq}, something horrible occurred")
        
        return range(first_indice, first_indice + len(cdr))

    def __weighted_embedderat(self, seq : str, idcs : List[int], weights : List[float]):

        s = ' '.join(seq)
        encoded_input = self.tokenizer(s, return_tensors='pt')
        
        if torch.cuda.is_available():
            encoded_input.to('cuda:0')
        
        output = self.emb_model(**encoded_input)
        tensor = output.to_tuple()[0].detach()
        
        if torch.cuda.is_available():
            tensor = tensor.cpu()
        
        embedding = tensor.numpy()[0]
        indices = np.array(idcs, dtype=int) + 1 # NOTE: adding one because of the start token
        embedding = np.sum(embedding[idcs] * np.array(weights).reshape(-1, 1), axis=0) / np.sum(weights)

        return [embedding]

    def __get_embeddings(self, row : pd.Series, cdr_column : CDRColumns) -> List[List[float]]:
        cdr_prob_col = CDRProbColumns.LIGHT
        seq_col = 'light'
        if cdr_column == CDRColumns.HEAVY:
            cdr_prob_col = CDRProbColumns.HEAVY
            seq_col = 'heavy'

        split_cdr_probs = [element for (_, cdr_prob) in row[cdr_prob_col].items() for element in list(map(float, cdr_prob.split()))]
        split_cdr_indices = [element for (_, cdr) in row[cdr_column].items() for element in self.__cdr_indice_finder(row[seq_col], cdr)]

        if len(split_cdr_probs) != len(split_cdr_indices):
            raise AssertionError(f"{__class__.__name__} :: generate_fingerprints : {row['pdb']} created a list of cdrs probs with length that did not match with the cdr indices length")

        return self.__weighted_embedderat(row[seq_col], split_cdr_indices, split_cdr_probs)