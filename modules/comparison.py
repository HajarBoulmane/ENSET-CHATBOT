import ollama
import pandas as pd
import os

from modules.metrics import generate_response


BENCHMARK_QUESTIONS = [
    {
        "category": "Explication",
        "question": "Explique simplement ce qu'est le Machine Learning."
    },
    {
        "category": "Raisonnement",
        "question": "Un train parcourt 120 km en 2 heures. Quelle est sa vitesse moyenne ? Explique ton raisonnement."
    },
    {
        "category": "Code Python",
        "question": "Ecris une fonction Python qui vérifie si un nombre est premier."
    },
    {
        "category": "Synthèse",
        "question": "Résume en trois phrases le rôle de l'intelligence artificielle dans l'éducation."
    },
    {
        "category": "Traduction",
        "question": "Traduis en français : Artificial intelligence can help students learn more effectively."
    }
]


def compare_models(model1, model2, question, options):

    response1, metrics1 = generate_response(
        model1,
        [{"role": "user", "content": question}],
        options
    )

    response2, metrics2 = generate_response(
        model2,
        [{"role": "user", "content": question}],
        options
    )

    return {
        "response1": response1,
        "response2": response2,
        "metrics1": metrics1,
        "metrics2": metrics2
    }


def run_benchmark(models, options, progress_callback=None):

    results = []

    for model in models:

        ollama.generate(model=model, prompt="")  # préchargement non mesuré

        for item in BENCHMARK_QUESTIONS:

            response, metrics = generate_response(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": item["question"]
                    }
                ],
                options=options
            )

            row = {
                "category": item["category"],
                "question": item["question"],
                "model": model,
                "response": response,
                "response_time_s": metrics["response_time_s"],
                "ttft_s": metrics["ttft_s"],
                "generated_tokens": metrics["generated_tokens"],
                "tokens_per_second": metrics["tokens_per_second"],
                "cpu_avg_percent": metrics["cpu_avg_percent"],
                "cpu_max_percent": metrics["cpu_max_percent"],
                "ram_avg_percent": metrics["ram_avg_percent"],
                "ram_max_percent": metrics["ram_max_percent"]
            }

            results.append(row)

            if progress_callback:
                progress_callback(len(results), len(BENCHMARK_QUESTIONS) * len(models))

        ollama.generate(model=model, keep_alive=0)  # libère la RAM

    return pd.DataFrame(results)


def save_results(dataframe):

    os.makedirs("results", exist_ok=True)

    path = "results/benchmarks.csv"

    dataframe.to_csv(
        path,
        mode="a",
        header=not os.path.exists(path),
        index=False,
        encoding="utf-8-sig"
    )

    return path
