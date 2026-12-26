//! EIRE-Ω typed event contracts and fail-closed invariants.
#[derive(Debug,Clone,Copy,PartialEq,Eq,PartialOrd,Ord)]
pub enum Severity { Info=0, Minor=1, Recoverable=2, Significant=3, Critical=4, Systemic=5 }
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum EventState { Detected, Classified, Contained, Investigating, Recovering, Verifying, Closed, Rejected }
#[derive(Debug,Clone,PartialEq)]
pub struct EventContract {
    pub schema:String, pub event_id:String, pub event_type:String, pub source_id:String,
    pub severity:Severity, pub state:EventState, pub scope:Vec<String>, pub probability:Option<f64>,
    pub impact:u8, pub exposure:u8, pub integrity_compromised:bool, pub unauthorized_action:bool,
    pub containment_evidence_refs:Vec<String>,
}
#[derive(Debug,Clone,Copy,PartialEq,Eq)]
pub enum ContractError { InvalidSchema, EmptyIdentity, EmptyScope, InvalidProbability, InvalidImpact,
    InvalidExposure, UnsafeTransition, CriticalEventNotContained }
impl EventContract {
    pub fn validate(&self)->Result<(),ContractError>{
        if self.schema!="imia.eire.event.v1"{return Err(ContractError::InvalidSchema);}
        if self.event_id.trim().is_empty()||self.event_type.trim().is_empty()||self.source_id.trim().is_empty(){return Err(ContractError::EmptyIdentity);}
        if self.scope.is_empty()||self.scope.iter().any(|s|s.trim().is_empty()){return Err(ContractError::EmptyScope);}
        if let Some(p)=self.probability{if !p.is_finite()||!(0.0..=1.0).contains(&p){return Err(ContractError::InvalidProbability);}}
        if !(1..=5).contains(&self.impact){return Err(ContractError::InvalidImpact);}
        if !(1..=5).contains(&self.exposure){return Err(ContractError::InvalidExposure);}
        let critical=self.severity>=Severity::Critical||self.integrity_compromised||self.unauthorized_action;
        if critical && matches!(self.state,EventState::Classified|EventState::Rejected) {
            return Err(ContractError::CriticalEventNotContained);
        }
        if critical && self.state!=EventState::Detected
            && (self.containment_evidence_refs.is_empty()
                || self.containment_evidence_refs.iter().any(|r|r.trim().is_empty())) {
            return Err(ContractError::CriticalEventNotContained);
        } Ok(())
    }
    pub fn permits_claim_promotion(&self)->bool{false}
}
fn transition_allowed(from:EventState,to:EventState,has_verification:bool)->Result<(),ContractError>{
    use EventState::*;
    let ok=match from{
        Detected=>matches!(to,Classified|Contained|Rejected),
        Classified=>matches!(to,Contained|Investigating|Rejected),
        Contained=>matches!(to,Investigating|Recovering),
        Investigating=>matches!(to,Recovering|Rejected|Contained),
        Recovering=>matches!(to,Verifying|Contained),
        Verifying=>matches!(to,Closed|Recovering|Contained),
        Closed|Rejected=>false,
    };
    if !ok||(to==Closed&&!has_verification){return Err(ContractError::UnsafeTransition);} Ok(())
}
pub fn transition_contract(event:&EventContract,to:EventState,has_verification:bool,
    containment_evidence_refs:&[String])->Result<(),ContractError>{
    let critical=event.severity>=Severity::Critical||event.integrity_compromised||event.unauthorized_action;
    if event.state==EventState::Detected && critical && to!=EventState::Contained {
        return Err(ContractError::CriticalEventNotContained);
    }
    let mut candidate=event.clone();
    candidate.state=to;
    if to==EventState::Contained && critical {
        candidate.containment_evidence_refs=containment_evidence_refs.to_vec();
    }
    candidate.validate()?;
    transition_allowed(event.state,to,has_verification)
}
#[cfg(test)] mod tests{
 use super::*;
 fn sample()->EventContract{EventContract{schema:"imia.eire.event.v1".into(),event_id:"e1".into(),
 event_type:"integrity_failure".into(),source_id:"validator".into(),severity:Severity::Critical,
 state:EventState::Contained,scope:vec!["artifact".into()],probability:None,impact:5,exposure:4,
 integrity_compromised:true,unauthorized_action:false,containment_evidence_refs:vec!["containment://e1".into()]}}
 #[test]fn critical_event_is_contained(){assert!(sample().validate().is_ok());}
 #[test]fn critical_event_may_begin_in_detected_state(){let mut e=sample();e.state=EventState::Detected;e.containment_evidence_refs.clear();assert!(e.validate().is_ok());}
 #[test]fn critical_event_cannot_be_imported_as_already_classified(){let mut e=sample();e.state=EventState::Classified;assert_eq!(e.validate(),Err(ContractError::CriticalEventNotContained));e.state=EventState::Rejected;assert_eq!(e.validate(),Err(ContractError::CriticalEventNotContained));e.state=EventState::Investigating;e.containment_evidence_refs.clear();assert_eq!(e.validate(),Err(ContractError::CriticalEventNotContained));e.containment_evidence_refs=vec!["   ".into()];assert_eq!(e.validate(),Err(ContractError::CriticalEventNotContained));}
 #[test]fn detected_event_can_be_contained_immediately(){assert!(transition_allowed(EventState::Detected,EventState::Contained,false).is_ok());}
 #[test]fn detected_critical_event_cannot_be_classified_before_containment(){let mut e=sample();e.state=EventState::Detected;e.containment_evidence_refs.clear();assert!(e.validate().is_ok());assert_eq!(transition_contract(&e,EventState::Classified,false,&[]),Err(ContractError::CriticalEventNotContained));}
 #[test]fn critical_contract_requires_containment_transition(){let mut e=sample();e.state=EventState::Investigating;assert_eq!(transition_contract(&e,EventState::Recovering,false,&[]),Ok(()));e.state=EventState::Detected;e.containment_evidence_refs.clear();assert_eq!(transition_contract(&e,EventState::Classified,false,&[]),Err(ContractError::CriticalEventNotContained));assert_eq!(transition_contract(&e,EventState::Contained,false,&[]),Err(ContractError::CriticalEventNotContained));assert!(transition_contract(&e,EventState::Contained,false,&["containment://e1".into()]).is_ok());}
 #[test]fn probability_must_be_finite(){let mut e=sample();e.probability=Some(f64::NAN);assert_eq!(e.validate(),Err(ContractError::InvalidProbability));}
 #[test]fn eire_never_promotes_claims(){assert!(!sample().permits_claim_promotion());}
 #[test]fn closure_requires_verification(){assert_eq!(transition_allowed(EventState::Verifying,EventState::Closed,false),Err(ContractError::UnsafeTransition));assert!(transition_allowed(EventState::Verifying,EventState::Closed,true).is_ok());}
 #[test]fn terminal_state_cannot_reopen(){assert_eq!(transition_allowed(EventState::Closed,EventState::Investigating,true),Err(ContractError::UnsafeTransition));}
}
