"""HTTP API for batch predictions.

    pip install fastapi uvicorn
    python serve.py --config cfg.yaml --ckpt best.ckpt --port 8000

    curl -X POST localhost:8000/predict -H 'Content-Type: application/json' -d '{
      "items": [{"id": "p1", "smiles": "CC(=O)N...", "poi_seq": "MKT...",
                 "e3_ligase": "CRBN", "cell_type": "HEK293"}],
      "mc_samples": 20}'

Endpoints: GET /health, GET /info, POST /predict (interactive docs at /docs).
Inference is serialised with a lock (one model instance); run several worker
processes for throughput.
"""
from __future__ import annotations
import argparse
import threading
from typing import List, Optional

from utils.serving_utils import items_to_frame, frame_to_records

MAX_ITEMS_DEFAULT = 1000


def create_app(predictor, max_items: int = MAX_ITEMS_DEFAULT):
    """Build the FastAPI app around any object with `.predict(df, ...)` and `.info()`."""
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel, Field

    class Item(BaseModel):
        id: Optional[str] = Field(None, description='Echoed back in the result.')
        smiles: str
        poi_seq: Optional[str] = None
        e3_ligase: Optional[str] = None
        cell_type: Optional[str] = None

    class PredictRequest(BaseModel):
        items: List[Item]
        mc_samples: Optional[int] = Field(None, ge=0, le=200,
                                          description='Override MC-dropout passes.')
        threshold: Optional[float] = Field(None, ge=0, le=1)

    app = FastAPI(title='PROTAC degradation predictor', version='1.0')
    lock = threading.Lock()

    @app.get('/health')
    def health():
        return {'status': 'ok'}

    @app.get('/info')
    def info():
        return {**predictor.info(), 'max_items': max_items}

    @app.post('/predict')
    def predict(req: PredictRequest):
        items = [i.model_dump() if hasattr(i, 'model_dump') else i.dict() for i in req.items]
        try:
            frame = items_to_frame(items, max_items)
            with lock:
                out = predictor.predict(frame, req.mc_samples, req.threshold)
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e))
        input_cols = {'Smiles', 'poi_seq', 'e3_ligase', 'cell_type'}
        results = frame_to_records(out.drop(columns=[c for c in out if c in input_cols]),
                                   ids=[i['id'] for i in items])
        return {'task': predictor.info()['task'], 'n': len(results),
                'n_invalid': sum(not r['valid'] for r in results),
                'warnings': out.attrs.get('warnings', []), 'results': results}

    return app


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--config', required=True)
    p.add_argument('--ckpt', nargs='+', required=True)
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--port', type=int, default=8000)
    p.add_argument('--mc-samples', type=int, default=20)
    p.add_argument('--temperature', default=None)
    p.add_argument('--threshold', type=float, default=0.5)
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--device', default='cpu')
    p.add_argument('--max-items', type=int, default=MAX_ITEMS_DEFAULT)
    args = p.parse_args(argv)
    import uvicorn
    from utils.inference import Predictor
    predictor = Predictor(args.config, args.ckpt, args.device, args.mc_samples,
                          args.temperature, args.threshold, args.batch_size)
    uvicorn.run(create_app(predictor, args.max_items), host=args.host, port=args.port)


if __name__ == '__main__':
    main()
