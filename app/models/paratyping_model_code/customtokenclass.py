from transformers import BertPreTrainedModel, BertModel
from torch import nn
from torch.nn import CrossEntropyLoss
import torch
from transformers.modeling_outputs import TokenClassifierOutput 
import numpy as np

class CustomizedTokenClassification(BertPreTrainedModel):

    def __init__(self, config):
        self.run_device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        super().__init__(config)
        self.num_labels = config.num_labels

        self.bert = BertModel(config, add_pooling_layer=False)
        self.dropout = nn.Dropout(config.hidden_dropout_prob)

        self.classifier = nn.Linear(config.hidden_size, config.num_labels)
        self.lstm = 0
        self.lstm_dimension = 0
        self.restrictedLoss = 0
        if self.lstm > 0:
            self.classifier = nn.Linear(2 * self.lstm_dimension, config.num_labels)
            self.birnn = nn.LSTM(config.hidden_size+7, self.lstm_dimension, num_layers=1, bidirectional=True, batch_first=True)

        #self.crf = CRF(config.num_labels, batch_first=True)
        self.init_weights()


    def forward(
        self,
        input_ids=None,
        attention_mask=None,
        token_type_ids=None,
        position_ids=None,
        head_mask=None,
        inputs_embeds=None,
        labels=None,
        output_attentions=None,
        output_hidden_states=None,
        return_dict=None,
    ):
        return_dict = return_dict if return_dict is not None else self.config.use_return_dict

        outputs = self.bert(
            input_ids,
            attention_mask=attention_mask,
            token_type_ids=token_type_ids,
            position_ids=position_ids,
            head_mask=head_mask,
            inputs_embeds=inputs_embeds,
            output_attentions=output_attentions,
            output_hidden_states=output_hidden_states,
            return_dict=return_dict,
        )
        if self.lstm > 0:
            input_tokens = self.get_tokens(input_ids.tolist())
            features = [self.gen_miller_features("".join(tokens)) for tokens in input_tokens]
            sequence_output = outputs[0]
            sequence_output = torch.cat([sequence_output, torch.Tensor(features, device=self.run_device)], 2)
            #print ("concat shape:", sequence_output.shape)
            sequence_output, _ = self.birnn(sequence_output)
            sequence_output = self.dropout(sequence_output)
            logits = self.classifier(sequence_output)
        else:
            sequence_output = outputs[0]
            sequence_output = self.dropout(sequence_output)
            logits = self.classifier(sequence_output)

        loss = None
        if labels is not None:
            loss_fct = CrossEntropyLoss()
            # Only keep active parts of the loss
            if attention_mask is not None:
                active_loss = attention_mask.view(-1) == 1
                active_logits = logits.view(-1, self.num_labels)
                active_labels = torch.where(
                    active_loss, labels.view(-1), torch.tensor(loss_fct.ignore_index).type_as(labels)
                )
                if self.restrictedLoss > 0:
                    cd3_mask = active_labels != -100
                    new_active_labels = torch.masked_select(active_labels,cd3_mask)
                    cd3_mask = cd3_mask.unsqueeze(0)
                    #print (cd3_mask)
                    cd3_mask = torch.transpose(cd3_mask, 0, 1)
                    #print (cd3_mask)
                    cd3_mask = cd3_mask.repeat(1,2)
                    #print ("cd3_mask:", cd3_mask)
                    new_active_logits = torch.masked_select(active_logits, cd3_mask).reshape(-1,2)
                    loss = loss_fct(new_active_logits, new_active_labels)
                else:
                    loss = loss_fct(active_logits, active_labels)
            else:
                loss = loss_fct(logits.view(-1, self.num_labels), labels.view(-1))

        if not return_dict:
            output = (logits,) + outputs[2:]
            return ((loss,) + output) if loss is not None else output
        #loss = -1*self.crf(logits, labels, mask=attention_mask.byte())
        return TokenClassifierOutput(
            loss=loss,
            logits=logits,
            hidden_states=outputs.hidden_states,
            attentions=outputs.attentions,
        )
    
    def get_tokens(sefl, token_ids):
        #print ("ids:", len(ids))
        tokens = "CSTPAGNDEQHRKMILVFYWX"
        ids = [23, 10, 15, 16, 6, 7, 17, 14, 9, 18, 22, 13, 12, 21, 11, 5, 8, 19, 20, 24, 25]
        
        token_id_map = {}
        for i in range(len(tokens)):
            token_id_map[ids[i]] = tokens[i]
        token_id_map[2] = 'X'
        token_id_map[3] = 'X'
        token_id_map[0] = 'X'
        returned = []
        for token_id in token_ids:
            temp = []
            for id in token_id:
                temp.append(token_id_map[id])
            returned.append(temp)
        return returned
    
    def aa_features(self):
        # Meiler's features
        prop1 = [
            [1.77, 0.13, 2.43,  1.54,  6.35, 0.17, 0.41],
            [1.31, 0.06, 1.60, -0.04,  5.70, 0.20, 0.28],
            [3.03, 0.11, 2.60,  0.26,  5.60, 0.21, 0.36],
            [2.67, 0.00, 2.72,  0.72,  6.80, 0.13, 0.34],
            [1.28, 0.05, 1.00,  0.31,  6.11, 0.42, 0.23],
            [0.00, 0.00, 0.00,  0.00,  6.07, 0.13, 0.15],
            [1.60, 0.13, 2.95, -0.60,  6.52, 0.21, 0.22],
            [1.60, 0.11, 2.78, -0.77,  2.95, 0.25, 0.20],
            [1.56, 0.15, 3.78, -0.64,  3.09, 0.42, 0.21],
            [1.56, 0.18, 3.95, -0.22,  5.65, 0.36, 0.25],
            [2.99, 0.23, 4.66,  0.13,  7.69, 0.27, 0.30],
            [2.34, 0.29, 6.13, -1.01, 10.74, 0.36, 0.25],
            [1.89, 0.22, 4.77, -0.99,  9.99, 0.32, 0.27],
            [2.35, 0.22, 4.43,  1.23,  5.71, 0.38, 0.32],
            [4.19, 0.19, 4.00,  1.80,  6.04, 0.30, 0.45],
            [2.59, 0.19, 4.00,  1.70,  6.04, 0.39, 0.31],
            [3.67, 0.14, 3.00,  1.22,  6.02, 0.27, 0.49],
            [2.94, 0.29, 5.89,  1.79,  5.67, 0.30, 0.38],
            [2.94, 0.30, 6.47,  0.96,  5.66, 0.25, 0.41],
            [3.21, 0.41, 8.08,  2.25,  5.94, 0.32, 0.42],
            [0.00, 0.00, 0.00,  0.00,  0.00, 0.00, 0.00]
        ]
        return np.array(prop1)

    def one_to_number(self, res_str):
            aa_s = "CSTPAGNDEQHRKMILVFYWX"
            return [aa_s.index(r) for r in res_str]

    def gen_miller_features (self, res_seq_one):	
        ints = self.one_to_number(res_seq_one)
        feats = self.aa_features()[ints]
        return feats