"""
Fuzzy Logic Risk Assessment Module for CodeSentinel
Implements intelligent fuzzy inference system for vulnerability risk scoring
"""

import yaml
import logging
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import skfuzzy as fuzz
from skfuzzy import control as ctrl
import os
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.github_analyzer import FileInfo
from src.risk_scorer import RiskAssessment

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FuzzyRiskResult:
    """Enhanced risk assessment result with fuzzy logic details"""
    risk_score: float
    priority: str
    sla_hours: Optional[int]
    vulnerability_count: int
    category: str
    security_relevance: str
    
    # Fuzzy-specific data
    confidence_interval: Tuple[float, float]  # (min, max) confidence range
    activated_rules: List[str]  # Rules that fired during inference
    membership_degrees: Dict[str, float]  # Input membership values
    component_scores: Dict[str, float]  # Individual component contributions
    reasoning: Optional[str] = None
    
    # Comparison with rule-based system
    rule_based_score: Optional[float] = None
    score_difference: Optional[float] = None


class FuzzyRiskAssessment:
    """Fuzzy Logic Risk Assessment Engine"""
    
    def __init__(self, config_path: str = "fuzzy_risk_config.yaml"):
        """Initialize fuzzy risk assessment engine"""
        self.config_path = config_path
        self.config = self._load_config()
        
        # Initialize fuzzy control system
        self._setup_fuzzy_variables()
        self._setup_membership_functions()
        self._setup_fuzzy_rules()
        self._create_control_system()
        
        logger.info("Fuzzy risk assessment engine initialized successfully")
    
    def _load_config(self) -> Dict[str, Any]:
        """Load fuzzy logic configuration from YAML file"""
        try:
            with open(self.config_path, 'r') as file:
                config = yaml.safe_load(file)
                logger.debug(f"Loaded fuzzy configuration: {self.config_path}")
                return config
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_path} not found, using defaults")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Error loading config {self.config_path}: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Provide default fuzzy logic configuration"""
        return {
            'fuzzy_logic': {
                'enabled': True,
                'membership_functions': {
                    'code_criticality': {
                        'low': [0, 0, 2, 4],
                        'medium': [2, 5, 8],
                        'high': [6, 8, 10, 10],
                        'critical_infrastructure': [8, 9, 10, 10]
                    },
                    'vulnerability_severity': {
                        'minimal': [0, 0, 1, 3],
                        'moderate': [2, 4, 6],
                        'severe': [5, 7, 9],
                        'critical': [8, 9, 10, 10]
                    },
                    'exposure_level': {
                        'protected': [0, 0, 2, 4],
                        'exposed': [3, 5, 7],
                        'highly_exposed': [6, 8, 10, 10]
                    },
                    'confidence_factor': {
                        'low_confidence': [0, 0, 0.3, 0.5],
                        'medium_confidence': [0.4, 0.6, 0.8],
                        'high_confidence': [0.7, 0.8, 1, 1]
                    },
                    'risk_level': {
                        'very_low': [0, 0, 1, 2],
                        'low': [1, 2.5, 4],
                        'medium': [3, 5, 7],
                        'high': [6, 7.5, 9],
                        'very_high': [8, 9, 10, 10]
                    }
                },
                'rules': [
                    # Critical infrastructure rules
                    "IF code_criticality IS critical_infrastructure THEN risk_level IS very_high",
                    "IF code_criticality IS high AND vulnerability_severity IS critical THEN risk_level IS very_high",
                    
                    # High risk combinations
                    "IF code_criticality IS high AND vulnerability_severity IS severe THEN risk_level IS high",
                    "IF exposure_level IS highly_exposed AND vulnerability_severity IS severe THEN risk_level IS high",
                    "IF exposure_level IS highly_exposed AND vulnerability_severity IS moderate THEN risk_level IS medium",
                    
                    # Medium risk scenarios
                    "IF code_criticality IS medium AND vulnerability_severity IS severe THEN risk_level IS medium",
                    "IF code_criticality IS high AND vulnerability_severity IS moderate THEN risk_level IS medium",
                    "IF exposure_level IS exposed AND vulnerability_severity IS moderate THEN risk_level IS low",
                    
                    # Low risk scenarios
                    "IF code_criticality IS low AND vulnerability_severity IS moderate THEN risk_level IS low",
                    "IF exposure_level IS protected AND vulnerability_severity IS severe THEN risk_level IS medium",
                    "IF code_criticality IS low AND vulnerability_severity IS minimal THEN risk_level IS very_low",
                    
                    # Confidence adjustments
                    "IF confidence_factor IS high_confidence AND risk_level IS medium THEN risk_level IS medium",
                    "IF confidence_factor IS low_confidence AND risk_level IS high THEN risk_level IS medium"
                ],
                'rule_weights': {
                    'critical_infrastructure': 1.0,
                    'exposure_based': 0.8,
                    'authentication_priority': 0.9,
                    'confidence_adjustment': 0.7
                }
            },
            'priority_thresholds': {
                'critical': 8.0,
                'high': 6.0,
                'medium': 4.0,
                'low': 2.0
            },
            'sla_hours': {
                'critical': 4,
                'high': 24,
                'medium': 72,
                'low': 168,
                'info': None
            }
        }
    
    def _setup_fuzzy_variables(self):
        """Setup fuzzy input and output variables"""
        # Input variables
        self.code_criticality = ctrl.Antecedent(np.arange(0, 11, 0.1), 'code_criticality')
        self.vulnerability_severity = ctrl.Antecedent(np.arange(0, 11, 0.1), 'vulnerability_severity')
        self.exposure_level = ctrl.Antecedent(np.arange(0, 11, 0.1), 'exposure_level') 
        self.confidence_factor = ctrl.Antecedent(np.arange(0, 1.1, 0.01), 'confidence_factor')
        
        # Output variable
        self.risk_level = ctrl.Consequent(np.arange(0, 11, 0.1), 'risk_level')
        
        logger.debug("Fuzzy variables initialized")
    
    def _setup_membership_functions(self):
        """Setup membership functions for all fuzzy variables"""
        config = self.config['fuzzy_logic']['membership_functions']
        
        # Code criticality membership functions
        cc_config = config['code_criticality']
        self.code_criticality['low'] = fuzz.trapmf(self.code_criticality.universe, cc_config['low'])
        self.code_criticality['medium'] = fuzz.trimf(self.code_criticality.universe, cc_config['medium'])
        self.code_criticality['high'] = fuzz.trapmf(self.code_criticality.universe, cc_config['high'])
        self.code_criticality['critical_infrastructure'] = fuzz.trapmf(self.code_criticality.universe, cc_config['critical_infrastructure'])
        
        # Vulnerability severity membership functions
        vs_config = config['vulnerability_severity']
        self.vulnerability_severity['minimal'] = fuzz.trapmf(self.vulnerability_severity.universe, vs_config['minimal'])
        self.vulnerability_severity['moderate'] = fuzz.trimf(self.vulnerability_severity.universe, vs_config['moderate'])
        self.vulnerability_severity['severe'] = fuzz.trimf(self.vulnerability_severity.universe, vs_config['severe'])
        self.vulnerability_severity['critical'] = fuzz.trapmf(self.vulnerability_severity.universe, vs_config['critical'])
        
        # Exposure level membership functions
        el_config = config['exposure_level']
        self.exposure_level['protected'] = fuzz.trapmf(self.exposure_level.universe, el_config['protected'])
        self.exposure_level['exposed'] = fuzz.trimf(self.exposure_level.universe, el_config['exposed'])
        self.exposure_level['highly_exposed'] = fuzz.trapmf(self.exposure_level.universe, el_config['highly_exposed'])
        
        # Confidence factor membership functions
        cf_config = config['confidence_factor']
        self.confidence_factor['low_confidence'] = fuzz.trapmf(self.confidence_factor.universe, cf_config['low_confidence'])
        self.confidence_factor['medium_confidence'] = fuzz.trimf(self.confidence_factor.universe, cf_config['medium_confidence'])
        self.confidence_factor['high_confidence'] = fuzz.trapmf(self.confidence_factor.universe, cf_config['high_confidence'])
        
        # Risk level membership functions (output)
        rl_config = config['risk_level']
        self.risk_level['very_low'] = fuzz.trapmf(self.risk_level.universe, rl_config['very_low'])
        self.risk_level['low'] = fuzz.trimf(self.risk_level.universe, rl_config['low'])
        self.risk_level['medium'] = fuzz.trimf(self.risk_level.universe, rl_config['medium'])
        self.risk_level['high'] = fuzz.trimf(self.risk_level.universe, rl_config['high'])
        self.risk_level['very_high'] = fuzz.trapmf(self.risk_level.universe, rl_config['very_high'])
        
        logger.debug("Membership functions configured")
    
    def _setup_fuzzy_rules(self):
        """Setup fuzzy rules based on configuration"""
        self.rules = []
        rule_configs = self.config['fuzzy_logic']['rules']
        
        for i, rule_text in enumerate(rule_configs):
            try:
                # Parse rule text and create fuzzy rule
                rule = self._parse_rule(rule_text, f"rule_{i}")
                if rule:
                    self.rules.append(rule)
            except Exception as e:
                logger.warning(f"Failed to parse rule '{rule_text}': {e}")
        
        logger.info(f"Configured {len(self.rules)} fuzzy rules")
    
    def _parse_rule(self, rule_text: str, rule_name: str) -> Optional[ctrl.Rule]:
        """Parse natural language rule into fuzzy rule object"""
        try:
            # Simple rule parser - can be enhanced for more complex syntax
            # Example: "IF code_criticality IS high AND vulnerability_severity IS critical THEN risk_level IS very_high"
            
            parts = rule_text.split(' THEN ')
            if len(parts) != 2:
                return None
                
            antecedent_text = parts[0].replace('IF ', '').strip()
            consequent_text = parts[1].strip()
            
            # Parse antecedent (conditions)
            antecedent = self._parse_antecedent(antecedent_text)
            
            # Parse consequent (conclusion)
            consequent = self._parse_consequent(consequent_text)
            
            if antecedent is not None and consequent is not None:
                return ctrl.Rule(antecedent, consequent, label=rule_name)
                
        except Exception as e:
            logger.error(f"Error parsing rule '{rule_text}': {e}")
            
        return None
    
    def _parse_antecedent(self, text: str):
        """Parse antecedent part of fuzzy rule"""
        # Handle AND conditions
        conditions = text.split(' AND ')
        antecedent_parts = []
        
        for condition in conditions:
            condition = condition.strip()
            # Parse: "variable IS value"
            if ' IS ' in condition:
                var_name, value = condition.split(' IS ')
                var_name = var_name.strip()
                value = value.strip()
                
                # Map variable names to fuzzy variables
                if var_name == 'code_criticality':
                    antecedent_parts.append(self.code_criticality[value])
                elif var_name == 'vulnerability_severity':
                    antecedent_parts.append(self.vulnerability_severity[value])
                elif var_name == 'exposure_level':
                    antecedent_parts.append(self.exposure_level[value])
                elif var_name == 'confidence_factor':
                    antecedent_parts.append(self.confidence_factor[value])
        
        # Combine with AND operator
        if len(antecedent_parts) == 1:
            return antecedent_parts[0]
        elif len(antecedent_parts) > 1:
            result = antecedent_parts[0]
            for part in antecedent_parts[1:]:
                result = result & part
            return result
            
        return None
    
    def _parse_consequent(self, text: str):
        """Parse consequent part of fuzzy rule"""
        # Parse: "variable IS value"
        if ' IS ' in text:
            var_name, value = text.split(' IS ')
            var_name = var_name.strip()
            value = value.strip()
            
            if var_name == 'risk_level':
                return self.risk_level[value]
                
        return None
    
    def _create_control_system(self):
        """Create fuzzy control system from rules"""
        try:
            self.risk_ctrl = ctrl.ControlSystem(self.rules)
            self.risk_simulation = ctrl.ControlSystemSimulation(self.risk_ctrl)
            logger.debug("Fuzzy control system created successfully")
        except Exception as e:
            logger.error(f"Failed to create fuzzy control system: {e}")
            raise
    
    def calculate_code_criticality(self, file_info: FileInfo) -> float:
        """Calculate code criticality score from LLM metadata"""
        llm_metadata = file_info.llm_metadata or {}
        category = llm_metadata.get('category', 'other')
        security_relevance = llm_metadata.get('security_relevance', 'low')
        
        # Base scores from category
        category_scores = {
            'authentication': 9.5,
            'api': 8.0,
            'data-processing': 7.0,
            'config': 6.5,
            'frontend': 4.0,
            'build': 3.0,
            'test': 2.0,
            'documentation': 1.0,
            'other': 3.5
        }
        
        base_score = category_scores.get(category, 3.5)
        
        # Adjust by security relevance
        relevance_multipliers = {'high': 1.2, 'medium': 1.0, 'low': 0.8}
        multiplier = relevance_multipliers.get(security_relevance, 1.0)
        
        # Special case for critical infrastructure
        if category == 'authentication' and security_relevance == 'high':
            base_score = 10.0  # Critical infrastructure
        
        final_score = min(10.0, base_score * multiplier)
        return round(final_score, 2)
    
    def calculate_vulnerability_severity_score(self, vulnerabilities: List[Dict]) -> float:
        """Calculate aggregated vulnerability severity score"""
        if not vulnerabilities:
            return 0.0
        
        severity_weights = {'critical': 10, 'high': 7, 'medium': 4, 'low': 1, 'info': 0.5}
        
        # Calculate weighted average severity
        total_weight = sum(severity_weights.get(v.get('severity', 'low'), 1) for v in vulnerabilities)
        avg_severity = total_weight / len(vulnerabilities)
        
        # Apply count multiplier (more vulnerabilities = higher risk)
        count_multiplier = min(2.0, 1.0 + (len(vulnerabilities) - 1) * 0.15)
        
        # Critical/high vulnerability boost
        critical_high_count = sum(1 for v in vulnerabilities 
                                 if v.get('severity') in ['critical', 'high'])
        if critical_high_count >= 2:
            avg_severity += 1.0
        
        final_score = min(10.0, avg_severity * count_multiplier)
        return round(final_score, 2)
    
    def calculate_exposure_level(self, file_info: FileInfo) -> float:
        """Calculate exposure level based on file category and context"""
        llm_metadata = file_info.llm_metadata or {}
        category = llm_metadata.get('category', 'other')
        security_relevance = llm_metadata.get('security_relevance', 'low')
        
        # Base exposure by category
        category_exposure = {
            'api': 9.0,           # Highly exposed - external interfaces
            'frontend': 8.0,      # Exposed - client-facing
            'authentication': 7.5, # High exposure due to attack targeting
            'config': 6.0,        # Medium - if compromised, affects whole system
            'data-processing': 5.0, # Medium - internal but processes data
            'build': 3.0,         # Lower - internal tooling
            'test': 2.0,          # Protected - internal testing
            'documentation': 1.0,  # Minimal exposure
            'other': 4.0          # Default medium exposure
        }
        
        base_exposure = category_exposure.get(category, 4.0)
        
        # Adjust by security relevance
        if security_relevance == 'high':
            base_exposure *= 1.2
        elif security_relevance == 'low':
            base_exposure *= 0.8
        
        return min(10.0, round(base_exposure, 2))
    
    def assess_risk(self, file_info: FileInfo) -> FuzzyRiskResult:
        """Perform fuzzy risk assessment on a file"""
        vulnerabilities = file_info.vulnerabilities or []
        
        if not vulnerabilities:
            logger.debug(f"No vulnerabilities found for {file_info.path}, skipping fuzzy assessment")
            return None
        
        # Calculate fuzzy input values
        code_criticality = self.calculate_code_criticality(file_info)
        vuln_severity = self.calculate_vulnerability_severity_score(vulnerabilities)
        exposure = self.calculate_exposure_level(file_info)
        confidence = file_info.confidence_score or 0.5
        
        # Set inputs to fuzzy system
        try:
            self.risk_simulation.input['code_criticality'] = code_criticality
            self.risk_simulation.input['vulnerability_severity'] = vuln_severity
            self.risk_simulation.input['exposure_level'] = exposure
            self.risk_simulation.input['confidence_factor'] = confidence
            
            # Compute fuzzy inference
            self.risk_simulation.compute()
            
            # Get defuzzified output
            risk_score = self.risk_simulation.output['risk_level']
            risk_score = round(risk_score, 2)
            
            # Calculate membership degrees for inputs
            membership_degrees = self._calculate_membership_degrees(
                code_criticality, vuln_severity, exposure, confidence
            )
            
            # Determine priority and SLA
            priority = self._get_priority_level(risk_score)
            sla_hours = self._get_sla_hours(priority)
            
            # Extract metadata
            llm_metadata = file_info.llm_metadata or {}
            category = llm_metadata.get('category', 'other')
            security_relevance = llm_metadata.get('security_relevance', 'low')
            
            # Generate reasoning
            reasoning = self._generate_fuzzy_reasoning(
                file_info, code_criticality, vuln_severity, 
                exposure, confidence, risk_score, membership_degrees
            )
            
            # Create component scores
            component_scores = {
                'code_criticality': code_criticality,
                'vulnerability_severity': vuln_severity,
                'exposure_level': exposure,
                'confidence_factor': confidence,
                'final_risk_score': risk_score
            }
            
            # Calculate confidence interval (simple approach)
            confidence_range = self._calculate_confidence_interval(risk_score, confidence)
            
            logger.debug(f"Fuzzy risk assessment for {file_info.path}: {risk_score} ({priority})")
            
            return FuzzyRiskResult(
                risk_score=risk_score,
                priority=priority,
                sla_hours=sla_hours,
                vulnerability_count=len(vulnerabilities),
                category=category,
                security_relevance=security_relevance,
                confidence_interval=confidence_range,
                activated_rules=self._get_activated_rules(),  # Simplified for now
                membership_degrees=membership_degrees,
                component_scores=component_scores,
                reasoning=reasoning
            )
            
        except Exception as e:
            logger.error(f"Fuzzy assessment failed for {file_info.path}: {e}")
            return None
    
    def _calculate_membership_degrees(self, code_crit: float, vuln_sev: float, 
                                    exposure: float, confidence: float) -> Dict[str, float]:
        """Calculate membership degrees for input values"""
        degrees = {}
        
        # Code criticality degrees
        degrees['code_criticality'] = {
            'low': float(fuzz.interp_membership(self.code_criticality.universe, self.code_criticality['low'].mf, code_crit)),
            'medium': float(fuzz.interp_membership(self.code_criticality.universe, self.code_criticality['medium'].mf, code_crit)),
            'high': float(fuzz.interp_membership(self.code_criticality.universe, self.code_criticality['high'].mf, code_crit)),
            'critical_infrastructure': float(fuzz.interp_membership(self.code_criticality.universe, self.code_criticality['critical_infrastructure'].mf, code_crit))
        }
        
        # Vulnerability severity degrees
        degrees['vulnerability_severity'] = {
            'minimal': float(fuzz.interp_membership(self.vulnerability_severity.universe, self.vulnerability_severity['minimal'].mf, vuln_sev)),
            'moderate': float(fuzz.interp_membership(self.vulnerability_severity.universe, self.vulnerability_severity['moderate'].mf, vuln_sev)),
            'severe': float(fuzz.interp_membership(self.vulnerability_severity.universe, self.vulnerability_severity['severe'].mf, vuln_sev)),
            'critical': float(fuzz.interp_membership(self.vulnerability_severity.universe, self.vulnerability_severity['critical'].mf, vuln_sev))
        }
        
        # Exposure level degrees
        degrees['exposure_level'] = {
            'protected': float(fuzz.interp_membership(self.exposure_level.universe, self.exposure_level['protected'].mf, exposure)),
            'exposed': float(fuzz.interp_membership(self.exposure_level.universe, self.exposure_level['exposed'].mf, exposure)),
            'highly_exposed': float(fuzz.interp_membership(self.exposure_level.universe, self.exposure_level['highly_exposed'].mf, exposure))
        }
        
        # Confidence factor degrees
        degrees['confidence_factor'] = {
            'low_confidence': float(fuzz.interp_membership(self.confidence_factor.universe, self.confidence_factor['low_confidence'].mf, confidence)),
            'medium_confidence': float(fuzz.interp_membership(self.confidence_factor.universe, self.confidence_factor['medium_confidence'].mf, confidence)),
            'high_confidence': float(fuzz.interp_membership(self.confidence_factor.universe, self.confidence_factor['high_confidence'].mf, confidence))
        }
        
        return degrees
    
    def _get_priority_level(self, risk_score: float) -> str:
        """Determine priority level based on risk score"""
        thresholds = self.config['priority_thresholds']
        
        if risk_score >= thresholds.get('critical', 8.0):
            return 'CRITICAL'
        elif risk_score >= thresholds.get('high', 6.0):
            return 'HIGH'
        elif risk_score >= thresholds.get('medium', 4.0):
            return 'MEDIUM'
        elif risk_score >= thresholds.get('low', 2.0):
            return 'LOW'
        else:
            return 'INFO'
    
    def _get_sla_hours(self, priority: str) -> Optional[int]:
        """Get SLA hours for priority level"""
        sla_hours = self.config['sla_hours']
        return sla_hours.get(priority.lower(), None)
    
    def _calculate_confidence_interval(self, risk_score: float, confidence: float) -> Tuple[float, float]:
        """Calculate confidence interval for risk score"""
        # Simple confidence interval based on LLM confidence
        uncertainty = (1.0 - confidence) * 2.0  # Max uncertainty of 2 points
        min_score = max(0.0, risk_score - uncertainty)
        max_score = min(10.0, risk_score + uncertainty)
        return (round(min_score, 2), round(max_score, 2))
    
    def _get_activated_rules(self) -> List[str]:
        """Get list of activated rules (simplified implementation)"""
        # This would require more complex introspection of the fuzzy system
        # For now, return placeholder
        return ["fuzzy_inference_completed"]
    
    def _generate_fuzzy_reasoning(self, file_info: FileInfo, code_crit: float, 
                                vuln_sev: float, exposure: float, confidence: float,
                                risk_score: float, membership_degrees: Dict) -> str:
        """Generate human-readable reasoning for fuzzy assessment"""
        
        vulnerabilities = file_info.vulnerabilities or []
        llm_metadata = file_info.llm_metadata or {}
        category = llm_metadata.get('category', 'other')
        
        # Build reasoning components
        reasons = []
        
        # Vulnerability summary
        if vulnerabilities:
            severity_counts = {}
            for v in vulnerabilities:
                severity = v.get('severity', 'low')
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
            
            severity_summary = ", ".join([f"{count} {severity}" 
                                        for severity, count in severity_counts.items()])
            reasons.append(f"{len(vulnerabilities)} vulnerabilities: {severity_summary}")
        
        # Fuzzy component analysis
        reasons.append(f"Code criticality: {code_crit}/10 ({category})")
        reasons.append(f"Vulnerability severity: {vuln_sev}/10")
        reasons.append(f"Exposure level: {exposure}/10")
        
        # Confidence impact
        if confidence < 0.7:
            reasons.append(f"Low LLM confidence ({confidence:.2f}) increases uncertainty")
        elif confidence > 0.9:
            reasons.append(f"High LLM confidence ({confidence:.2f}) increases certainty")
        
        # Dominant membership
        max_memberships = {}
        for var_name, degrees in membership_degrees.items():
            if var_name != 'confidence_factor':  # Skip confidence for this summary
                max_degree = max(degrees.values())
                max_label = max(degrees, key=degrees.get)
                if max_degree > 0.5:  # Only mention significant memberships
                    max_memberships[var_name] = (max_label, max_degree)
        
        if max_memberships:
            membership_summary = ", ".join([f"{var}: {label} ({degree:.2f})" 
                                          for var, (label, degree) in max_memberships.items()])
            reasons.append(f"Fuzzy memberships: {membership_summary}")
        
        return "; ".join(reasons)


# Convenience function for backward compatibility
def calculate_fuzzy_risk_score(file_info: FileInfo, config_path: str = "fuzzy_risk_config.yaml") -> float:
    """Calculate risk score using fuzzy logic"""
    engine = FuzzyRiskAssessment(config_path)
    result = engine.assess_risk(file_info)
    return result.risk_score if result else 0.0


def get_fuzzy_priority(risk_score: float, config_path: str = "fuzzy_risk_config.yaml") -> str:
    """Get priority level for a given fuzzy risk score"""
    engine = FuzzyRiskAssessment(config_path)
    return engine._get_priority_level(risk_score)
