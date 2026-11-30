# Post-Training LLMs: From Introduction to Frontier

A visual, first-principles guide to modern LLM post-training, from supervised fine-tuning and RLHF to the research questions shaping the field in November 2026.

**The central question:** Pre-training teaches models to predict language. How do we turn that capability into reliable reasoning, instruction following, and useful behaviour?

Rather than treating SFT, PPO, DPO, and GRPO as isolated algorithms, this guide decomposes post-training into interchangeable components:

**Task Selection → Response Generation → Evaluation → Learning Signal → Model Update**

Each stage presents design choices, computational trade-offs, and opportunities for new research.

## What's covered?

**Part I — Understanding post-training**
- Why pre-training alone is insufficient.
- The anatomy of a post-training system: datasets, feedback, reward models, verifiers, and optimisation.
- SFT, PPO, DPO, and GRPO, explained through intuition, visualisations, and descriptive mathematics.
- The evolution of post-training methods and an example of a modern training recipe (Tulu 3).

**Part II — Research at the frontier**
- **Creating vs eliciting intelligence:** Does RL teach new reasoning capabilities, or make existing ones more accessible?
- **Why LLMs sound the same:** Human preferences, stylistic convergence, and the unintended consequences of feedback.
- **Reward and optimisation biases:** What happens when models exploit our evaluation methods rather than learn the behaviours we intended?
- **The Bitter Lesson:** Does modern post-training contradict or reinforce the argument for general, compute-scalable learning methods?

## Additional resources

The article includes several reference materials for researchers:

- **Research timeline:** Evolution of post-training methods from 2017 to 2026, including their innovations and limitations.
- **Component taxonomy:** A breakdown of the design choices available at each stage of post-training.
- **Practical heuristics:** Evidence-backed research observations, alongside their limitations and failure cases.
- **Training recipes:** A comparison of publicly documented post-training procedures across major AI labs.

## Repository

The article is written in LaTeX.

- `main.tex` — Main article and appendices.
- `bib.bib` — Research references.
- `figures/` — Diagrams and illustrations.

To compile locally, with a LaTeX distribution, `latexmk`, and Biber installed:

```bash
latexmk -pdf main.tex
```

## Scope

This is an educational research guide, not an implementation or benchmark study. Its goal is to build intuition, connect research directions, and expose the choices researchers make when designing post-training systems.

The discussion is based on published research and publicly documented methods through November 2026. 

I love to speculate, sorry. I made it clear when I do so, hopefully!



## Outputs

You can read `main.tex` if you're a psycho, or you can access the `.html` and `.doc` Output Artifacts from the [Actions](https://github.com/henry-dev-atkins/AlphaXiv-PostTrainingEvolution/actions) for human reading.


---

**Author:** [Henry Atkins](https://github.com/henryat44)  
**Last updated:** 30 November 2026