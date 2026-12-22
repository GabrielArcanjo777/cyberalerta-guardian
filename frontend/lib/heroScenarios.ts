import type {Locale} from '@/lib/i18n'
import heroScenarios from './heroScenarios.json'

// Texto, risco e alerta vêm do JSON que o teste do backend confere com o motor
// real (backend/app/tests/test_home_cumpre_o_que_promete.py). As mensagens ficam
// em português nos dois idiomas porque as regras só leem português.
type ScenarioId = 'pix' | 'fake_bank' | 'fake_link'
export type HeroScenario = {
  id:string
  message:string
  risk:string
  alerted:boolean
  score:number
  signals:Array<{id:string; weight:number}>
  tag:string
  outcome:string
}

const scenarioCopy:Record<Locale, Record<ScenarioId, {tag:string; outcome:string}>> = {
  'pt-BR': {
    pix: {tag:'Golpe do Pix', outcome:'Risco alto. O contato de confiança é avisado: confirme por ligação antes de transferir.'},
    fake_bank: {tag:'Falso banco', outcome:'Risco alto. O contato de confiança é avisado: banco não pede código de SMS.'},
    fake_link: {tag:'Link falso', outcome:'Risco médio. Vira caso no console para revisão, sem alerta.'},
  },
  'en-US': {
    pix: {tag:'Pix scam', outcome:'High risk. The trusted contact is alerted: confirm by phone before any transfer.'},
    fake_bank: {tag:'Fake bank', outcome:'High risk. The trusted contact is alerted: banks never ask for an SMS code.'},
    fake_link: {tag:'Fake link', outcome:'Medium risk. Logged in the console for review, with no alert.'},
  },
}

export function heroScenariosFor(locale:Locale):HeroScenario[]{
  return heroScenarios.map(scenario=>({...scenario, ...scenarioCopy[locale][scenario.id as ScenarioId]}))
}
