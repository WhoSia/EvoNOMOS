"""Prediction seal before label join; digest is not proof of chronological custody."""
from frame import digest
from scoring import score

def freeze(manifest,predictions,models):
    unknown=[{'id':r['id'],'label':'unknown'} for r in manifest]
    score(manifest,unknown,predictions,models)
    return {'manifest_sha256':digest(manifest),'predictions_sha256':digest(predictions),'models_sha256':digest(models),'decision_count':len(manifest),'prediction_count':len(predictions)}

def evaluate(receipt,manifest,predictions,models,labels):
    if receipt!=freeze(manifest,predictions,models):raise ValueError('sealed prediction input mismatch')
    return score(manifest,labels,predictions,models)
