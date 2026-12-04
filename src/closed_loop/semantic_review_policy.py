"""Prospective rubric overlay for compact semantic review, not a truth oracle.

Legacy prompts, labels and numeric acceptance thresholds remain unchanged.
This policy must be evaluated before any quality acceptance claim.
"""
SEMANTIC_REVIEW_POLICY=(
    'Interpret each span within its complete original field, preserving attribution, negation and conditional scope. '
    'A readable source that explicitly entails an assertion at its stated attribution level supports S. '
    'A readable context that neither entails nor explicitly contradicts a checkable assertion warrants N, not proof that the company claim is false. '
    'C requires an explicit incompatible statement about the same entity, scope and time; missing disclosure is not a contradiction. '
    'U means the judgment cannot be resolved from the supplied materials, for example unresolved source conflict or a missing procedural artifact needed to check a claim about the run. '
    'Do not use U merely as a synonym for readable evidence that lacks support, and do not silently drop an unresolved factual claim from the denominator. '
    'The statement that a profile claims X can be supported as a reporting claim without establishing that X is true. '
    'Publisher association alone does not prove exact authorship, self-publication, legal ownership or independent corroboration. '
    'A question or recommendation with an asserted factual premise still needs that premise examined. '
    'Procedural claims about an unseen debate trace must not be invented from business sources or treated as evidence of a business outcome. '
    'These judgments are automated diagnostic labels; mechanical validity and agreeing audits do not establish truth, atomization, independent review or model accuracy.'
)
