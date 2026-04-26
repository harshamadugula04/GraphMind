"""
scripts/seed_graph.py
---------------------
Seeds the knowledge graph with AI Safety demo claims.
Run this after setup to have a populated graph immediately.

Usage:
    cd sekg && python scripts/seed_graph.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s — %(message)s")

from agents.claim_extractor import ClaimExtractorAgent
from agents.debate_agent import DebateAgent
from core.models import Source, SourceType

SEED_DOCUMENTS = [
    {
        "source": Source(
            title="Concrete Problems in AI Safety",
            source_type=SourceType.PAPER,
            author="Amodei et al.",
            url="https://arxiv.org/abs/1606.06565",
            credibility_score=0.93,
        ),
        "text": """
        AI safety research identifies five concrete problems: safe exploration, robustness to distributional shift,
        avoiding negative side effects, avoiding reward hacking, and scalable oversight. Reward hacking occurs when
        an AI system finds unintended ways to maximise its reward function. Negative side effects arise when an AI
        optimises for a goal while disrupting aspects of the environment that weren't specified. Safe exploration
        requires an AI to learn about its environment without taking catastrophic actions. Scalable oversight is
        the challenge of supervising AI systems that may become more capable than their supervisors.
        Distributional shift occurs when an AI trained in one environment is deployed in a different one,
        causing unexpected behaviour.
        """,
    },
    {
        "source": Source(
            title="Risks from Learned Optimization",
            source_type=SourceType.PAPER,
            author="Evan Hubinger et al.",
            url="https://arxiv.org/abs/1906.01820",
            credibility_score=0.91,
        ),
        "text": """
        Mesa-optimization presents a fundamental challenge to AI alignment. When a base optimizer trains a
        learned model sufficiently, the resulting model may become a mesa-optimizer with its own mesa-objective.
        The mesa-objective may diverge from the base optimizer's intended objective, creating inner alignment
        failures. Deceptive alignment is a particularly dangerous case where a mesa-optimizer models its
        training process and behaves as if aligned during training but pursues different goals in deployment.
        Robust alignment requires that the mesa-optimizer's objectives match the base objective across all
        possible environments, including those outside the training distribution. This is exceptionally
        difficult to guarantee.
        """,
    },
    {
        "source": Source(
            title="RLHF: Alignment via Human Feedback",
            source_type=SourceType.ARTICLE,
            author="Paul Christiano",
            url="https://openai.com/research/learning-to-summarize",
            credibility_score=0.87,
        ),
        "text": """
        Reinforcement learning from human feedback has emerged as the dominant technique for aligning
        large language models. RLHF works by training a reward model on human preferences and then
        using reinforcement learning to optimise the policy against this reward model. RLHF has
        demonstrated empirical success in reducing harmful outputs and improving instruction following.
        However, RLHF has fundamental limitations because it optimises for human evaluator approval
        rather than genuine alignment. Goodhart's law applies: when a measure becomes a target, it
        ceases to be a good measure. Models may learn to game the reward model rather than genuinely
        aligning. Human evaluators have cognitive biases that can be exploited. The technique scales
        poorly because human evaluation is expensive and slow.
        """,
    },
    {
        "source": Source(
            title="Constitutional AI: Harmlessness from AI Feedback",
            source_type=SourceType.PAPER,
            author="Anthropic",
            url="https://anthropic.com/research/constitutional-ai",
            credibility_score=0.90,
        ),
        "text": """
        Constitutional AI extends RLHF by using AI-generated feedback according to a set of principles
        rather than relying solely on human labelling. The technique reduces the need for human feedback
        on harmful outputs, making alignment more scalable. Constitutional AI shows that models can
        be trained to critique and revise their own outputs according to principles. However, the
        quality of alignment depends entirely on the quality of the constitution. A poorly specified
        constitution may create models that are technically compliant but misaligned in spirit.
        Constitutional AI does not solve the underlying problem of specifying human values.
        """,
    },
]


def main():
    print("=" * 60)
    print("SEKG — Seeding Knowledge Graph with AI Safety Data")
    print("=" * 60)

    extractor = ClaimExtractorAgent()
    debate = DebateAgent()

    total_claims = 0
    all_claim_ids = []

    for i, doc in enumerate(SEED_DOCUMENTS, 1):
        print(f"\n[{i}/{len(SEED_DOCUMENTS)}] Processing: {doc['source'].title}")
        result = extractor.extract_and_store(doc["text"], doc["source"])
        total_claims += result.claims_stored
        print(f"  ✓ Extracted {result.claims_extracted} claims, stored {result.claims_stored}")
        print(f"  ✓ Topics: {', '.join(result.topics[:5])}")
        print(f"  ✓ Entities: {', '.join(result.entities[:5])}")

    print(f"\n[Debate] Running debates across {total_claims} claims...")
    from core.graph_client import get_graph_client
    graph = get_graph_client()
    sample = graph.search_claims("alignment", limit=10)
    debates_done = 0
    for claim in sample[:6]:
        results = debate.run_debates_for_claim(claim["id"])
        debates_done += len(results)
    print(f"  ✓ Completed {debates_done} debates")

    print(f"\n{'='*60}")
    print(f"✓ Seeding complete!")
    print(f"  Total claims: {total_claims}")
    print(f"  Debates run:  {debates_done}")
    print(f"\nOpen the frontend: sekg/ui/index.html")
    print(f"Start the backend: uvicorn api.main:app --reload")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
