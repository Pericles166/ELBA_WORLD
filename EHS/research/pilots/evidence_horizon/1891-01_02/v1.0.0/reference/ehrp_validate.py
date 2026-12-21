import json,sys
from pathlib import Path
QUALIFIED_INSTITUTIONS=set(['INS-AUT-GER-LEAD', 'INS-BIH-PROTECTORATE', 'INS-ELB-ARMY', 'INS-ELB-COAST', 'INS-ELB-CROWN', 'INS-ELB-GOV', 'INS-ELB-LOCAL', 'INS-ELB-MARITIME', 'INS-ELB-REP', 'INS-GER-COMMON', 'INS-ITA-COMMON', 'INS-MUR-GOV', 'INS-PAP-GOV', 'INS-PRU-GOV', 'INS-RHE-COMMON', 'INS-SAV-GOV', 'INS-SWE-NOR-UNION', 'INS_AUT_VIENNA_CENTER', 'INS_AUT_WAR_MINISTRY', 'INS_ELB_CHAMBER', 'INS_ELB_CHANCERY', 'INS_ELB_COUNCIL_MIN', 'INS_ELB_COUNCIL_STATE', 'INS_ELB_MUNICIPAL', 'INS_ELB_SUPREME_COURT', 'INS_ELB_WAR_MARINE', 'INS_ESP_CONGRESS', 'INS_ESP_COUNCIL_MIN', 'INS_ESP_COURTS', 'INS_ESP_MIL_COMMAND', 'INS_ESP_SENATE', 'INS_GER_ARBITRATION', 'INS_GER_CHANCELLERY', 'INS_GER_CUSTOMS_COMMISSION', 'INS_GER_DIET', 'INS_GER_MIL_COMMITTEE', 'INS_GER_RPT_COMMISSION', 'INS_HUN_DIET', 'INS_HUN_HOME_DEFENSE', 'INS_ITA_ARBITRATION', 'INS_ITA_COUNCIL', 'INS_ITA_CRC_COMMISSION', 'INS_ITA_SECRETARIAT', 'INS_RHE_FEDERAL_GOVERNMENT', 'INS_RHE_FEDERAL_LEGISLATURE'])
FORBIDDEN_PAYLOAD_FIELDS={'target','intensity','effect_patch','applied_patch','perceived_state','document_text','fabricated_title','quote'}
def load(p): return json.loads(Path(p).read_text(encoding='utf-8'))
def emit(errors):
 print(json.dumps({'passed':not errors,'errors':errors},ensure_ascii=False,indent=2)); return 0 if not errors else 2
def episode(d):
 e=[]
 if d.get('schema')!='ELBA-EHRP-EVIDENCE-EPISODE-1': e.append('schema')
 if d.get('source_origin')!='INSTITUTIONALLY_ENTAILED_RECORD': e.append('source_origin')
 if d.get('institution_id') not in QUALIFIED_INSTITUTIONS: e.append('institution_not_qualified_explicit')
 if d.get('time_precision')!='MONTH': e.append('time_precision_must_be_month')
 if d.get('record_title') is not None or d.get('document_text') is not None: e.append('synthetic_document_prohibited')
 if d.get('model_only_input') is not False: e.append('model_only_prohibited')
 if d.get('synthetic_primary_source') is not False: e.append('synthetic_primary_source_prohibited')
 c=(d.get('historian_claim_ceiling') or '').lower()
 for bad in ['fra_2e','0.6','0.5','stimulate','conciliate','deter','challenge','sha256','hws']:
  if bad in c: e.append('claim_ceiling_leaks_model_field:'+bad)
 if d.get('public_horizon_admissible') and d.get('access_state')!='PUBLIC_CONTEMPORARY': e.append('public_horizon_access_mismatch')
 return e
def horizon(d):
 e=[]
 if d.get('id')=='EHRP-H2' and d.get('status')!='PENDING_FUTURE_CANON_NOT_INSTANTIATED': e.append('h2_must_be_pending')
 if d.get('id')=='EHRP-H1' and d.get('role')!='DIAGNOSTIC_NOT_A_SINGLE_HISTORIAN': e.append('h1_omniscience_risk')
 return e
def adjudication(d):
 e=[]
 if d.get('writer_packet_generated') is not False: e.append('writer_packet_must_not_exist')
 if d.get('general_history_triggered') is not False: e.append('general_history_must_not_trigger')
 if d.get('march_1891_authorized') is not False or d.get('march_1891_executed') is not False: e.append('march_prohibited')
 return e
def main():
 kind=sys.argv[1]; d=load(sys.argv[2])
 if kind=='episode': e=episode(d)
 elif kind=='horizon': e=horizon(d)
 elif kind=='adjudication': e=adjudication(d)
 else: e=['unknown_kind']
 raise SystemExit(emit(e))
if __name__=='__main__': main()
