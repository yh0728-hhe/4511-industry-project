"""Export a completed saved run as JSON/Markdown/static HTML without inference."""
import argparse,json
from pathlib import Path
from .research_report import build_research_report
from .research_report_renderer import render_report_html,render_report_markdown

def export_saved_report(run_dir,output_dir,*,execution_receipt=None):
    source=Path(run_dir).resolve(strict=True);target=Path(output_dir).resolve()
    if target==source or source in target.parents or target.exists():raise ValueError('REPORT_OUTPUT_MUST_BE_NEW_OUTSIDE_RUN')
    report,provenance=build_research_report(source,execution_receipt=execution_receipt)
    html=render_report_html(report);markdown=render_report_markdown(report)
    target.mkdir(parents=True,exist_ok=False)
    for name,value in [('report.json',report),('report_provenance.json',provenance)]:
        with (target/name).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2);stream.write('\n')
    (target/'report.html').write_text(html,encoding='utf-8');(target/'report.md').write_text(markdown,encoding='utf-8')
    return dict(status='RESEARCH_REPORT_EXPORTED',report_state=report['report_state'],decision=report['decision'],source_count=len(report['sources']),model_calls=0,network_calls=0,original_run_modified=False,Y_changed=False,training=False)

def main(argv=None):
    parser=argparse.ArgumentParser(description='Read-only saved-run report export; zero model/network calls.')
    parser.add_argument('--run-dir',required=True);parser.add_argument('--output-dir',required=True);parser.add_argument('--execution-receipt')
    args=parser.parse_args(argv)
    try:result=export_saved_report(args.run_dir,args.output_dir,execution_receipt=args.execution_receipt)
    except Exception:print('REJECTED: saved artifacts or report destination could not be verified.');return 1
    print(json.dumps(result));return 0
if __name__=='__main__':raise SystemExit(main())
