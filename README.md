# ENSET LLM Lab

Application Streamlit de discussion, de comparaison et d'évaluation de LLMs exécutés en local avec Ollama.

TP « Amélioration et évaluation d'un chatbot basé sur des LLMs locaux » (Pre. Ouhmida), réalisé par **Hajar Boulmane**, filière GLSID, ENSET Mohammedia.

Le rapport technique du TP est fourni dans `Rapport_TP_LLM_BoulmaneHajar.pdf`.

## Fonctionnalités

- **Conversations** : création, consultation, suppression, export TXT/JSON et sauvegarde sur disque.
- **Comparaison** : même question et mêmes paramètres pour deux modèles, réponses côte à côte.
- **Performances** : temps de réponse, TTFT, tokens générés, tokens/s, tableau et graphiques.
- **Benchmark** : cinq tâches (explication, raisonnement, code Python, synthèse, traduction), export CSV.
- **Ressources** : CPU, RAM et GPU NVIDIA si disponible.
- **Robustesse** : détection des modèles installés, messages d'erreur, indicateur de génération.

## Structure

```text
ENSET-CHATBOT/
├── app.py                  # Interface Streamlit
├── modules/
│   ├── chat.py             # Mode conversation
│   ├── comparison.py       # Comparaison et benchmark
│   ├── conversations.py    # Gestion et sauvegarde des conversations
│   ├── metrics.py          # Génération et mesures
│   └── monitoring.py       # Ressources matérielles
├── data/conversations/     # Historique local (non versionné)
├── results/benchmarks.csv  # Résultats expérimentaux
└── requirements.txt
```

## Prérequis

- Python 3 (testé avec 3.12.3)
- [Ollama](https://ollama.com) (testé avec 0.40.19)

## Installation

```bash
git clone https://github.com/HajarBoulmane/ENSET-CHATBOT.git
cd ENSET-CHATBOT
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Modèles

```bash
ollama pull llama3.2:1b
ollama pull qwen:0.5b
```

### Alternative : import de fichiers GGUF

Si `ollama pull` échoue (réseau lent), télécharger avec le navigateur :

- [qwen1_5-0_5b-chat-q4_k_m.gguf](https://huggingface.co/Qwen/Qwen1.5-0.5B-Chat-GGUF/tree/main) (Qwen)
- [Llama-3.2-1B-Instruct-Q4_K_M.gguf](https://huggingface.co/bartowski/Llama-3.2-1B-Instruct-GGUF/tree/main) (conversion communautaire)

Dans le dossier des fichiers :

```bash
cat > Modelfile.qwen <<'EOF'
FROM ./qwen1_5-0_5b-chat-q4_k_m.gguf
TEMPLATE """{{- range .Messages }}<|im_start|>{{ .Role }}
{{ .Content }}<|im_end|>
{{ end }}<|im_start|>assistant
"""
PARAMETER stop "<|im_end|>"
EOF
ollama create qwen:0.5b -f Modelfile.qwen

cat > Modelfile.llama <<'EOF'
FROM ./Llama-3.2-1B-Instruct-Q4_K_M.gguf
TEMPLATE """{{- range .Messages }}<|start_header_id|>{{ .Role }}<|end_header_id|>

{{ .Content }}<|eot_id|>{{ end }}<|start_header_id|>assistant<|end_header_id|>

"""
PARAMETER stop "<|eot_id|>"
EOF
ollama create llama3.2:1b -f Modelfile.llama
```

## Exécution

```bash
source .venv/bin/activate
streamlit run app.py
```

Ouvrir ensuite http://localhost:8501. Si Ollama est inaccessible :

```bash
sudo systemctl start ollama
```

## Résultats expérimentaux

Machine : Dell Latitude E7270, Intel Core i5-6300U @ 2,40 GHz (4 threads), 7,6 GiB de RAM, sans GPU NVIDIA, Ubuntu 24.04.5 LTS.

Paramètres : température 0,7, top-k 40, top-p 0,9, maximum 512 tokens. Modèles importés depuis les fichiers GGUF Q4_K_M ci-dessus.

Moyennes sur 50 exécutions (5 tâches × 5 exécutions × 2 modèles) :

| Indicateur | Llama 3.2 1B | Qwen 0.5B |
|---|---|---|
| Temps de réponse (s) | 18,87 | 5,44 |
| TTFT (s) | 0,76 | 0,25 |
| Tokens générés | 226 | 153 |
| Vitesse (tokens/s) | 13,21 | 31,81 |
| CPU moyen (%) | 71,75 | 69,25 |
| RAM système moyenne (%) | 79,47 | 75,20 |

Qwen 0.5B est plus rapide sur cette machine. Ces mesures n'évaluent pas la qualité des réponses : l'analyse qualitative est détaillée dans le rapport.

## Limites

- Les valeurs CPU et RAM concernent le système entier, pas uniquement le modèle.
- Le suivi GPU ne prend en charge que les cartes NVIDIA (`nvidia-smi`).
- Cinq exécutions par tâche et par modèle, sans écart-type : les mesures peuvent varier selon la charge de la machine.
- Résultats obtenus sur une seule machine, non généralisables.
