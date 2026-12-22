import React from 'react'
import AgentDecisionTrace from '@/components/AgentDecisionTrace'
import Card from '@/components/Card'
import InterventionPlaybook from '@/components/InterventionPlaybook'
import ManipulationBadges from '@/components/ManipulationBadges'
import ProofOfTrust from '@/components/ProofOfTrust'
import RiskScore from '@/components/RiskScore'
import TrustEvidenceCard from '@/components/TrustEvidenceCard'
import TrustLockCard from '@/components/TrustLockCard'
import type {AnalyzeResponse} from '@/lib/types'

/** Resultado do POST /analyze. Mostra só campos que o backend devolve. */
export default function AnalysisResult({analysis}:{analysis:AnalyzeResponse}){
  const {trusted_circle_alert: alert, trust_lock: lock} = analysis

  return (
    <div data-testid="analysis-result" className="grid gap-6 lg:grid-cols-[minmax(280px,0.92fr)_minmax(0,1.55fr)]">
      <div className="space-y-4">
        <RiskScore score={analysis.risk_score} level={analysis.risk_level} />
        <TrustLockCard activated={lock.activated} reason={lock.reason} message={lock.message} />
        {alert.should_alert && (
          <Card>
            <h3 className="text-lg font-bold text-slate-950">Mensagem para {alert.contact_name}</h3>
            <p className="mt-2 text-base leading-7 text-slate-700">{alert.message}</p>
            <p className="mt-3 text-sm text-slate-500">Texto sugerido. Esta tela não envia nada.</p>
          </Card>
        )}
      </div>

      <div className="space-y-4">
        <Card>
          <h2 className="text-xl font-bold tracking-tight text-slate-950 first-letter:uppercase">{analysis.scam_type}</h2>
          <p className="mt-2 text-base leading-7 text-slate-700">{analysis.user_message}</p>
          {analysis.manipulations.length > 0 && (
            <div className="mt-4"><ManipulationBadges items={analysis.manipulations} /></div>
          )}
        </Card>
        {analysis.trust_evidence.evidence.length > 0 && (
          <TrustEvidenceCard evidence={analysis.trust_evidence.evidence} />
        )}
        <ProofOfTrust items={analysis.proof_of_trust} />
        <InterventionPlaybook playbook={analysis.intervention_playbook} />
        <AgentDecisionTrace items={analysis.agent_decision_trace} />
      </div>
    </div>
  )
}
