from app.schemas.research import ResearchAnalysis
from app.services.analysis import validate_evidence


def test_evidence_validator_keeps_only_known_ids_and_verbatim_quotes():
    sources = [{
        "id": "source_1",
        "content": "Energy monitoring can help a campus identify unusual electricity use during quiet hours.",
    }]
    analysis = ResearchAnalysis.model_validate({
        "title": "Campus energy review",
        "executive_summary": "This summary describes the supplied campus energy material and its limits.",
        "findings": [{
            "claim": "Monitoring can reveal unusual electricity use.",
            "status": "supported",
            "explanation": "The retrieved text directly links monitoring with identifying unusual use.",
            "supporting_source_ids": ["source_1", "invented_source"],
            "conflicting_source_ids": [],
            "evidence_quotes": [
                {"source_id": "source_1", "relation": "supports", "quote": "help a campus identify unusual electricity use"},
                {"source_id": "source_1", "relation": "supports", "quote": "This quote was made up by the model."},
                {"source_id": "invented_source", "relation": "supports", "quote": "invented source excerpt goes here"},
            ],
        }, {
            "claim": "The evidence set has limits.",
            "status": "insufficient_evidence",
            "explanation": "The supplied test evidence is intentionally narrow and does not support a broader conclusion.",
            "supporting_source_ids": [],
            "conflicting_source_ids": [],
            "evidence_quotes": [],
        }],
        "limitations": [],
        "follow_up_questions": [],
    })

    findings = validate_evidence(analysis, sources)
    assert findings[0]["status"] == "supported"
    assert findings[0]["supporting_source_ids"] == ["source_1"]
    assert len(findings[0]["evidence_quotes"]) == 1
    assert findings[0]["evidence_quotes"][0]["quote"] == "help a campus identify unusual electricity use"


def test_evidence_without_a_valid_quote_becomes_insufficient():
    analysis = ResearchAnalysis.model_validate({
        "title": "Evidence gap review",
        "executive_summary": "The sources provided do not offer enough direct evidence for this claim.",
        "findings": [{
            "claim": "The campus reduced its total annual energy bill.",
            "status": "supported",
            "explanation": "The provided content does not include a verifiable passage for this claim.",
            "supporting_source_ids": ["source_1"],
            "conflicting_source_ids": [],
            "evidence_quotes": [{"source_id": "source_1", "relation": "supports", "quote": "This is not actually in the source text."}],
        }, {
            "claim": "The evidence set has limits.",
            "status": "insufficient_evidence",
            "explanation": "The supplied test evidence is intentionally narrow and does not support a broader conclusion.",
            "supporting_source_ids": [],
            "conflicting_source_ids": [],
            "evidence_quotes": [],
        }],
        "limitations": [],
        "follow_up_questions": [],
    })
    findings = validate_evidence(analysis, [{"id": "source_1", "content": "The source says nothing about a campus energy bill."}])
    assert findings[0]["status"] == "insufficient_evidence"
    assert findings[0]["supporting_source_ids"] == []
    assert findings[0]["evidence_quotes"] == []


def test_conflicting_status_requires_both_supporting_and_contradicting_quotes():
    analysis = ResearchAnalysis.model_validate({
        "title": "Source disagreement review",
        "executive_summary": "This test checks that conflict labels need evidence on both sides.",
        "findings": [{
            "claim": "The measure reduced electricity use.",
            "status": "conflicting_evidence",
            "explanation": "Only one supporting passage was provided in this test.",
            "supporting_source_ids": ["source_1"],
            "conflicting_source_ids": ["source_2"],
            "evidence_quotes": [{"source_id": "source_1", "relation": "supports", "quote": "The intervention reduced electricity use."}],
        }, {
            "claim": "There is not enough evidence about annual costs.",
            "status": "insufficient_evidence",
            "explanation": "The test material contains no direct cost information.",
            "supporting_source_ids": [],
            "conflicting_source_ids": [],
            "evidence_quotes": [],
        }],
        "limitations": [],
        "follow_up_questions": [],
    })
    findings = validate_evidence(analysis, [
        {"id": "source_1", "content": "The intervention reduced electricity use."},
        {"id": "source_2", "content": "A different source without a conflicting quote."},
    ])
    assert findings[0]["status"] == "partially_supported"
    assert findings[0]["conflicting_source_ids"] == []
