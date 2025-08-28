import torch
from enum import Enum

# NOTE man python iterators are useless why cant I use them like cpp
# had to create a wrapper to fix their bologna iterator
# I miss pointer :(
class Iterator:
    def __init__(self, iterator):
        self.iterator = iterator
        self.current = None
    def __next__(self):
        try:
            self.current = next(self.iterator)
        except StopIteration:
            self.current = None
        finally:
            return self.current

class ParatoperDataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __getitem__(self, idx):
        item = {key: torch.tensor(val[idx]) for key, val in self.encodings.items()}
        item['labels'] = torch.tensor(self.labels[idx])
        return item

    def __len__(self):
        return len(self.labels)

# NOTE need to preserve this order 1,2,3,...
class CDRColumns(list, Enum):
    HEAVY = ['cdrh1', 'cdrh2', 'cdrh3']
    LIGHT = ['cdrl1', 'cdrl2', 'cdrl3']

# NOTE need to preserve this order 1,2,3,...
class CDRProbColumns(list, Enum):
    HEAVY = ['ph1', 'ph2', 'ph3']
    LIGHT = ['pl1', 'pl2', 'pl3']