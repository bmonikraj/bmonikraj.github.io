+++
title = "Spectral Graph Merging (SGM): From Model Weights to Graph Signals"
date = 2026-12-19
description = "How graph wavelets help combine independently fine-tuned models while reducing interference between tasks."

[extra]
authors = [
    "Monik Raj Behera",
    "Zhan Su",
    "Prayag Tiwari",
    "Zahra Taghiyarrenani",
    "Yuantao Fan",
    "Thorsteinn S. Rögnvaldsson",
]
venue = "ICLR 2027 · Main Track"
reading_time = 4   # prose is ~740 words; the algorithm's LaTeX inflates Zola's count
links = [
    { name = "Paper", url = "https://openreview.net/forum?id=rq0YmhI2gJ" },
    { name = "Code", note = "will be released soon" },
]
+++

> **TL;DR** We treat model weight updates as graph signals. Low frequencies capture shared patterns, while higher frequencies capture task-specific changes that may conflict. **Spectral Graph Merging (SGM)** uses graph wavelets to merge these components separately, reducing interference between tasks.

## The Problem and Why It Matters

Models fine-tuned from the same pretrained model can develop different skills, such as coding, mathematical reasoning, and instruction following. Model merging aims to combine these skills into a single model without additional training.

The difference between the fine-tuned weights and the original pretrained weights is called a **task vector**. It represents the changes learned during fine-tuning.

$$
\tau_i = \theta_i - \theta_{\text{base}}
$$

However, weight updates that improve one task can degrade performance on another. This is known as **destructive interference**. The challenge is to identify which parts of these updates can be safely shared and which cause conflicts.

Solving this problem would allow us to combine independently learned capabilities, reuse existing models, and reduce the computational cost of training and deploying multiple specialized models.

## The Intuition Behind Graph Frequencies
The motivation for this work came from image fusion in signal processing. 
I have had experience with digital image processing and signal processing in my academic courseworks.
When combining images, we can decompose them into different frequency bands. Low frequencies capture the overall structure, while high frequencies capture finer details, such as edges and textures. Each band can then be combined differently before reconstructing the final image.

Neural network weights are also matrices. However, unlike pixels in an image, neighboring entries in a weight matrix do not necessarily share a meaningful spatial relationship. Instead, we use the connections between neurons to define this relationship through a graph.

This allows us to interpret weight updates at different graph frequencies:
- Low frequencies capture smooth variations across connected neurons, which may reflect knowledge shared across tasks.
- High frequencies capture sharper local variations, which may reflect task-specific knowledge and potential conflicts.

The intuition is simple: *if different frequency bands carry different information, why merge them all in the same way?*

## Model Merging Through Graph Wavelets

The key idea is to decompose task vectors into different frequency bands and merge each band separately. **Spectral Graph Merging (SGM)** consists of four steps:

1. **Graph representation.** We construct a shared bipartite graph from the normalized mean task vector, with input and output neurons as nodes. Individual task vectors are represented as signals on this graph.

2. **Spectral decomposition.** We apply the Graph Wavelet Transform (GWT) to decompose each task vector into multiple frequency bands, capturing both global structure and local variations.

3. **Multi-band merging.** We merge each frequency band separately, combining shared patterns and resolving conflicts through sign agreement and frequency-dependent thresholding.

4. **Reconstruction.** We apply the inverse GWT to reconstruct the merged task vector, rescale its energy to preserve the magnitude of the updates, and add it to the pretrained model.

## SGM in 80 seconds

{{ video(src="spectral-graph-merging.mp4", poster="spectral-graph-merging.jpg", caption="SGM end to end. The matrices are toy examples; the equations are the paper's.") }}

## Empirical Studies

### How Well Does SGM Work?

We evaluated SGM across language, vision-language, and vision models. SGM achieved the highest average performance in all eight model configurations reported in the paper.

| Benchmark | Model | Best Baseline | SGM (Ours) | Gain |
|---|---|---:|---:|---:|
| MergeBench | Gemma-2-2B | 38.10% | **41.30%** | +3.20 |
| MergeBench | Gemma-2-2B-IT | 52.70% | **54.80%** | +2.10 |
| MergeBench | Llama-3.2-3B | 38.70% | **42.50%** | +3.80 |
| MergeBench | Llama-3.2-3B-Instruct | 61.70% | **65.20%** | +3.50 |
| OptMerge | Qwen2-VL-7B | 63.30% | **63.72%** | +0.42 |
| CLIP | ViT-B/32 | 83.71% | **83.94%** | +0.23 |
| CLIP | ViT-B/16 | 87.33% | **87.39%** | +0.06 |
| CLIP | ViT-L/14 | 91.20% | **91.21%** | +0.01 |

*Gains are measured in percentage points against the strongest competing method for each model.*

**Key takeaway.** 
SGM delivers its largest gains on language models, improving average accuracy by 2.1 to 3.8 percentage points over the strongest baselines. Gains are smaller on vision-language and vision models, possibly due to more changes (task vector) in language models.

### What Makes SGM Work?

We conducted an ablation study on Llama-3.2-3B-Instruct to understand how each component contributes to merging performance.

| Component | Configuration | Avg. Accuracy | Change |
|---|---|---:|---:|
| **Full SGM** | **All components** | **65.20%** | — |
| Graph topology | Identity graph | 61.53% | −3.67 |
| | Random graph | 61.78% | −3.42 |
| | Base-model graph | 62.08% | −3.12 |
| Frequency bands | Low frequencies only | 62.97% | −2.23 |
| | Highest frequencies only | 60.84% | −4.36 |
| Band merging | DARE | 62.71% | −2.49 |
| | Element-wise maximum | 63.21% | −1.99 |
| | Element-wise mean | 63.00% | −2.20 |
| Energy rescaling | Disabled | 63.54% | −1.66 |

*Changes are measured in percentage points relative to full SGM.*

**Key findings**

- **Graph structure matters.** Replacing the task-derived graph reduces performance by over 3 percentage points.
- **Multiple frequency bands matter.** Keeping only one frequency band reduces performance by up to 4.36 percentage points.
- **How we merge matters.** Alternative merging strategies and removing energy rescaling consistently reduce performance.

These results suggest that both the graph structure and the information across multiple frequency bands contribute to SGM's performance.

## Beyond Model Merging: Insights and Opportunities

The results show that the structure of weight updates matters. By separating and merging task vectors across graph frequencies, SGM reduces interference and improves performance across language, vision, and vision-language models.

This opens several directions for *potential* future research and practical applications:

- **Adaptive model merging.** Learn which frequency bands to preserve, suppress, or combine based on task compatibility.
- **Federated learning.** Combine models trained on heterogeneous data across hospitals, banks, and edge devices without sharing raw data.
- **Continual learning.** Update coding assistants with new frameworks while preserving previously learned skills.
- **Modular foundation models.** Combine independently fine-tuned experts in mathematics, coding, and scientific reasoning.
- **Decentralized AI.** Enable autonomous agents to exchange and integrate learned capabilities through peer-to-peer model merging.
- **AI safety and alignment.** Integrate safety-related updates while preserving reasoning capabilities and domain expertise.
- **Model interpretability.** Investigate which spectral components encode shared knowledge, specialization, and conflicting behaviors.

These directions lead to a broader research question: **Can we use the spectral structure of neural networks to understand how knowledge is represented, combined, and transferred across models?**

## Citation

```bibtex
[To be updated]
```
