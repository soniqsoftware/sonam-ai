"""Generate Colab/Kaggle notebooks (valid nbformat JSON) — run once, commit outputs."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "notebooks"


def nb(cells):
    out = []
    for kind, src in cells:
        if kind == "md":
            out.append({"cell_type": "markdown", "id": f"{len(out):04d}", "metadata": {},
                        "source": [l + "\n" for l in src.splitlines()]})
        else:
            out.append({"cell_type": "code", "execution_count": None, "id": f"{len(out):04d}",
                        "metadata": {}, "outputs": [],
                        "source": [l + "\n" for l in src.splitlines()]})
    return {"cells": out, "metadata": {"kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python", "version": "3.11"}},
            "nbformat": 4, "nbformat_minor": 5}


def save(path, cells):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(nb(cells), ensure_ascii=False, indent=1))
    print("wrote", path.relative_to(ROOT.parent))


GUARD = '''MODEL_ID = ""  # <-- set to a small licensed HF model, e.g. "org/model-name"
if not MODEL_ID:
    raise RuntimeError("Set MODEL_ID to a small, license-verified HF model first (see ai/configs/base_model.example.json)")'''

save(ROOT / "colab/01_environment.ipynb", [
    ("md", "# SonaM.1 — 01 Environment\nCheck GPU, install training stack. Run this first in Colab (Runtime → GPU)."),
    ("code", '!pip install -U torch transformers datasets peft accelerate trl bitsandbytes evaluate huggingface_hub'),
    ("code", "import torch\nprint('PyTorch:', torch.__version__)\nprint('CUDA available:', torch.cuda.is_available())\nif torch.cuda.is_available():\n    print(torch.cuda.get_device_name(0))\nelse:\n    print('No GPU: fine for smoke tests only — real LoRA needs Colab/Kaggle GPU')"),
])

save(ROOT / "colab/02_dataset_prep.ipynb", [
    ("md", "# SonaM.1 — 02 Dataset preparation\nJSONL schema: `{\"instruction\": \"...\", \"output\": \"...\"}`. Validates, dedupes, detects Sinhala/English, splits."),
    ("code", "import json, random, re\nrows = [\n    {'instruction': 'Explain photosynthesis simply.', 'output': 'Plants use sunlight, water and CO2 to make food and oxygen.'},\n    {'instruction': 'ප්‍රකාශ සංස්ලේෂණය සරලව පැහැදිලි කරන්න.', 'output': 'ශාක සූර්ය ආලෝකය, ජලය සහ කාබන් ඩයොක්සයිඩ් භාවිත කර ආහාර හා ඔක්සිජන් සාදයි.'},\n]\n# TODO(user): replace rows with your licensed dataset (load via datasets.load_dataset or upload JSONL)"),
    ("code", "seen, clean = set(), []\nfor r in rows:\n    key = (r['instruction'].strip(), r['output'].strip())\n    if key not in seen and all(key):\n        seen.add(key); clean.append(r)\nprint(f'{len(rows)} -> {len(clean)} after dedup')\nrandom.Random(42).shuffle(clean)\nn = len(clean); tr, va = clean[:int(n*.8)], clean[int(n*.8):int(n*.9)]\nprint('train/val/test:', len(tr), len(va), n-len(tr)-len(va))\nwith open('train.jsonl','w',encoding='utf-8') as f:\n    for r in tr: f.write(json.dumps(r, ensure_ascii=False)+'\\n')"),
])

save(ROOT / "colab/03_baseline.ipynb", [
    ("md", "# SonaM.1 — 03 Baseline evaluation\nEvaluate the *base* model before fine-tuning, so improvements are measurable."),
    ("code", GUARD),
    ("code", "from transformers import AutoModelForCausalLM, AutoTokenizer\nimport torch\ntok = AutoTokenizer.from_pretrained(MODEL_ID)\nmodel = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=torch.float16).cuda().eval() if torch.cuda.is_available() else AutoModelForCausalLM.from_pretrained(MODEL_ID).eval()\nprint('loaded', MODEL_ID)"),
    ("code", "prompts = ['Explain photosynthesis in two sentences.', 'ප්‍රකාශ සංස්ලේෂණය පහසුවෙන් පැහැදිලි කරන්න.']\nfor p in prompts:\n    ids = tok(p, return_tensors='pt').to(next(model.parameters()).device)\n    out = model.generate(**ids, max_new_tokens=80, do_sample=False)\n    print('PROMPT:', p, '\\nREPLY:', tok.decode(out[0], skip_special_tokens=True), '\\n---')"),
])

save(ROOT / "colab/04_lora_training.ipynb", [
    ("md", "# SonaM.1 — 04 LoRA fine-tuning (QLoRA)\nRegisters results afterwards: publish adapter to HF Hub, then record version+eval in Supabase via the API. Never commit weights to git."),
    ("code", GUARD + "\nimport torch\nassert torch.cuda.is_available(), 'GPU required for real training — enable Colab/Kaggle GPU'"),
    ("code", "from datasets import load_dataset\nfrom peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training\nfrom transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig\nimport torch\n\nds = load_dataset('json', data_files='train.jsonl', split='train')\ntok = AutoTokenizer.from_pretrained(MODEL_ID)\nmodel = AutoModelForCausalLM.from_pretrained(MODEL_ID, quantization_config=BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16))\nmodel = prepare_model_for_kbit_training(model)\nlora = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=['q_proj','k_proj','v_proj','o_proj'], task_type='CAUSAL_LM')\nmodel = get_peft_model(model, lora); model.print_trainable_parameters()"),
    ("code", "from trl import SFTTrainer, SFTConfig\ncfg = SFTConfig(output_dir='sonam-1-core-v0.1.0', per_device_train_batch_size=2, gradient_accumulation_steps=8, num_train_epochs=3, learning_rate=2e-4, logging_steps=5, save_strategy='epoch', report_to=[])\ntrainer = SFTTrainer(model=model, train_dataset=ds, args=cfg, formatting_func=lambda r: f\"Instruction: {r['instruction']}\\nOutput: {r['output']}\")\ntrainer.train()\ntrainer.model.save_pretrained('sonam-1-core-v0.1.0')  # then: huggingface_hub upload adapter + tokenizer + model card"),
])

save(ROOT / "colab/05_evaluation.ipynb", [
    ("md", "# SonaM.1 — 05 Evaluation\nKeyword/task scoring on held-out si/en prompts (`ai/benchmarks/baseline_si_en.jsonl` in the repo). Publish the report with the model card — no benchmark claims without this."),
    ("code", "import json\nbench = [json.loads(l) for l in open('baseline_si_en.jsonl', encoding='utf-8')] if False else [\n  {'id':'en-001','language':'en','prompt':'Explain photosynthesis in two sentences.','expected_keywords':['light','energy']},\n  {'id':'si-001','language':'si','prompt':'ප්‍රකාශ සංස්ලේෂණය පහසුවෙන් පැහැදිලි කරන්න.','expected_keywords':['ආලෝකය','ශක්තිය']}]"),
    ("code", "# generate(prompt) -> str  : wrap your fine-tuned model / adapter here\ndef score(gen):\n    hits = total = 0; rows = []\n    for b in bench:\n        reply = gen(b['prompt'])\n        ok = all(k.lower() in reply.lower() for k in b['expected_keywords'])\n        hits += ok; total += 1; rows.append({**b, 'reply': reply, 'pass': ok})\n    return {'accuracy': hits/total if total else 0, 'rows': rows}\nprint('Wire score() to your model, then save the JSON report next to the model card.')"),
])

save(ROOT / "kaggle/dataset_analysis.ipynb", [
    ("md", "# SonaM.1 (Kaggle) — Dataset analysis\nMirror of the Colab data step with Kaggle GPU quota in mind."),
    ("code", "import json, collections\nrows = [{'instruction':'Q?','output':'A.'}]  # TODO: load your Kaggle dataset here\nprint(collections.Counter(len(r['instruction'].split())>0 for r in rows))"),
])

save(ROOT / "kaggle/training.ipynb", [
    ("md", "# SonaM.1 (Kaggle) — LoRA training\nSame guarded workflow as Colab 04. Respect weekly GPU quota; checkpoint per epoch."),
    ("code", GUARD),
    ("code", "print('Follow notebooks/colab/04_lora_training.ipynb cells 3-4 with Kaggle paths (/kaggle/working).')"),
])

save(ROOT / "kaggle/benchmarking.ipynb", [
    ("md", "# SonaM.1 (Kaggle) — Benchmarking\nCompare base vs fine-tuned on the si/en baseline set; attach results to the model card."),
    ("code", "print('Use colab/05_evaluation.ipynb scoring; record per-language scores separately.')"),
])
print("done")
