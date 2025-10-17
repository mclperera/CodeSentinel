"""
Dual Risk Scoring Engine for CodeSentinel
Integrates both rule-based and fuzzy logic risk assessment systems
Provides migration support and comparative analysis
"""

import yaml
import logging
import os
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.github_analyzer import FileInfo
from src.risk_scorer import RiskScoringEngine, RiskAssessment
from src.fuzzy_risk_scorer import FuzzyRiskAssessment, FuzzyRiskResult

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class DualRiskResult:
    """Combined result from both rule-based and fuzzy risk assessment"""
    # Primary result (chosen based on configuration)
    primary_result: Union[RiskAssessment, FuzzyRiskResult]
    primary_method: str  # 'rule_based' or 'fuzzy_logic'
    
    # Secondary result (for comparison)
    secondary_result: Optional[Union[RiskAssessment, FuzzyRiskResult]] = None
    secondary_method: Optional[str] = None
    
    # Comparison metrics
    score_difference: Optional[float] = None
    priority_agreement: Optional[bool] = None
    
    # Metadata
    confidence_score: Optional[float] = None
    recommendation: Optional[str] = None
    flags: List[str] = None


class DualRiskScoringEngine:
    """
    Dual risk scoring engine that can use both rule-based and fuzzy logic systems
    Supports migration scenarios and comparative analysis
    """
    
    def __init__(self, 
                 rule_based_config: str = "risk_scoring_config.yaml",
                 fuzzy_config: str = "fuzzy_risk_config.yaml"):
        """Initialize dual risk scoring engine"""
        self.rule_based_config = rule_based_config
        self.fuzzy_config = fuzzy_config
        
        # Load configuration
        self.config = self._load_dual_config()
        
        # Initialize engines based on configuration
        self._initialize_engines()
        
        logger.info("Dual risk scoring engine initialized successfully")
    
    def _load_dual_config(self) -> Dict[str, Any]:
        """Load configuration from both config files"""
        config = {}
        
        # Load rule-based config
        try:
            with open(self.rule_based_config, 'r') as file:
                config['rule_based'] = yaml.safe_load(file)
        except FileNotFoundError:
            logger.warning(f"Rule-based config {self.rule_based_config} not found")
            config['rule_based'] = {}
        
        # Load fuzzy config
        try:
            with open(self.fuzzy_config, 'r') as file:
                config['fuzzy'] = yaml.safe_load(file)
        except FileNotFoundError:
            logger.warning(f"Fuzzy config {self.fuzzy_config} not found")
            config['fuzzy'] = self._get_default_fuzzy_config()
        
        return config
    
    def _get_default_fuzzy_config(self) -> Dict[str, Any]:
        """Provide default fuzzy configuration"""
        return {
            'fuzzy_logic': {'enabled': False},
            'migration': {
                'dual_scoring': False,
                'fuzzy_confidence_threshold': 0.8,
                'validation_mode': False
            }
        }
    
    def _initialize_engines(self):
        """Initialize rule-based and/or fuzzy engines based on configuration"""
        # Always initialize rule-based engine (fallback)
        try:
            self.rule_based_engine = RiskScoringEngine(self.rule_based_config)
            logger.debug("Rule-based engine initialized")
        except Exception as e:
            logger.error(f"Failed to initialize rule-based engine: {e}")
            self.rule_based_engine = None
        
        # Initialize fuzzy engine if enabled
        fuzzy_enabled = self.config.get('fuzzy', {}).get('fuzzy_logic', {}).get('enabled', False)
        if fuzzy_enabled:
            try:
                self.fuzzy_engine = FuzzyRiskAssessment(self.fuzzy_config)
                logger.debug("Fuzzy logic engine initialized")
            except Exception as e:
                logger.error(f"Failed to initialize fuzzy engine: {e}")
                self.fuzzy_engine = None
        else:
            self.fuzzy_engine = None
    
    def assess_risk(self, file_info: FileInfo) -> DualRiskResult:
        """
        Perform risk assessment using configured method(s)
        Returns comprehensive result with comparison data if dual scoring is enabled
        """
        migration_config = self.config.get('fuzzy', {}).get('migration', {})
        dual_scoring = migration_config.get('dual_scoring', False)
        validation_mode = migration_config.get('validation_mode', False)
        fuzzy_threshold = migration_config.get('fuzzy_confidence_threshold', 0.8)
        
        vulnerabilities = file_info.vulnerabilities or []
        if not vulnerabilities:
            logger.debug(f"No vulnerabilities found for {file_info.path}, skipping risk assessment")
            return None
        
        # Get LLM confidence for decision making
        confidence = file_info.confidence_score or 0.5
        
        # Determine primary method
        primary_method = self._choose_primary_method(confidence, fuzzy_threshold, validation_mode)
        
        # Perform primary assessment
        primary_result = self._perform_assessment(file_info, primary_method)
        
        # Perform secondary assessment if dual scoring is enabled
        secondary_result = None
        secondary_method = None
        if dual_scoring and primary_result:
            secondary_method = 'fuzzy_logic' if primary_method == 'rule_based' else 'rule_based'
            secondary_result = self._perform_assessment(file_info, secondary_method)
        
        # Calculate comparison metrics
        score_difference = None
        priority_agreement = None
        if primary_result and secondary_result:
            score_difference = abs(primary_result.risk_score - secondary_result.risk_score)
            priority_agreement = primary_result.priority == secondary_result.priority
        
        # Generate recommendation and flags
        recommendation, flags = self._generate_recommendation(
            primary_result, secondary_result, score_difference, 
            priority_agreement, confidence, migration_config
        )
        
        return DualRiskResult(
            primary_result=primary_result,
            primary_method=primary_method,
            secondary_result=secondary_result,
            secondary_method=secondary_method,
            score_difference=score_difference,
            priority_agreement=priority_agreement,
            confidence_score=confidence,
            recommendation=recommendation,
            flags=flags or []
        )
    
    def _choose_primary_method(self, confidence: float, fuzzy_threshold: float, 
                             validation_mode: bool) -> str:
        """Choose primary assessment method based on configuration and confidence"""
        
        # In validation mode, always use rule-based as primary
        if validation_mode:
            return 'rule_based'
        
        # If fuzzy engine is not available, use rule-based
        if not self.fuzzy_engine:
            return 'rule_based'
        
        # If rule-based engine is not available, use fuzzy
        if not self.rule_based_engine:
            return 'fuzzy_logic'
        
        # Choose based on LLM confidence
        if confidence >= fuzzy_threshold:
            return 'fuzzy_logic'
        else:
            return 'rule_based'
    
    def _perform_assessment(self, file_info: FileInfo, method: str) -> Optional[Union[RiskAssessment, FuzzyRiskResult]]:
        """Perform risk assessment using specified method"""
        try:
            if method == 'rule_based' and self.rule_based_engine:
                return self.rule_based_engine.calculate_risk_assessment(file_info)
            elif method == 'fuzzy_logic' and self.fuzzy_engine:
                return self.fuzzy_engine.assess_risk(file_info)
            else:
                logger.warning(f"Method {method} not available")
                return None
        except Exception as e:
            logger.error(f"Assessment failed with method {method}: {e}")
            return None
    
    def _generate_recommendation(self, primary: Union[RiskAssessment, FuzzyRiskResult], 
                               secondary: Optional[Union[RiskAssessment, FuzzyRiskResult]],
                               score_diff: Optional[float], priority_agree: Optional[bool],
                               confidence: float, migration_config: Dict) -> tuple:
        """Generate recommendation and flags based on assessment results"""
        
        recommendation = None
        flags = []
        
        if not primary:
            return "Assessment failed", ["assessment_failed"]
        
        # Check for large score differences
        max_diff = migration_config.get('max_score_difference', 2.0)
        if score_diff and score_diff > max_diff:
            flags.append("large_score_difference")
            recommendation = f"Score difference ({score_diff:.2f}) exceeds threshold ({max_diff}), manual review recommended"
        
        # Check for priority disagreements
        if secondary and not priority_agree:
            flags.append("priority_disagreement")
            if not recommendation:
                recommendation = f"Priority disagreement: {primary.priority} vs {secondary.priority}, review recommended"
        
        # Check confidence levels
        if confidence < 0.5:
            flags.append("low_confidence")
            if not recommendation:
                recommendation = f"Low LLM confidence ({confidence:.2f}), consider additional review"
        
        # High risk with low confidence
        if primary.priority in ['CRITICAL', 'HIGH'] and confidence < 0.7:
            flags.append("high_risk_low_confidence")
            if not recommendation:
                recommendation = f"High risk with moderate confidence, validate findings"
        
        # Agreement between methods
        if secondary and priority_agree and score_diff and score_diff < 1.0:
            flags.append("methods_agree")
            if not recommendation:
                recommendation = "Both methods agree, assessment reliable"
        
        # Default recommendation
        if not recommendation:
            recommendation = f"Assessment complete using {primary.__class__.__name__}"
        
        return recommendation, flags
    
    def calculate_simple_risk_score(self, file_info: FileInfo) -> float:
        """Simple interface for backward compatibility"""
        result = self.assess_risk(file_info)
        return result.primary_result.risk_score if result and result.primary_result else 0.0
    
    def get_priority_level(self, risk_score: float) -> str:
        """Get priority level for a given risk score"""
        # Use rule-based thresholds as default
        if self.rule_based_engine:
            return self.rule_based_engine.get_priority_level(risk_score)
        elif self.fuzzy_engine:
            return self.fuzzy_engine._get_priority_level(risk_score)
        else:
            # Fallback thresholds
            if risk_score >= 8.0:
                return 'CRITICAL'
            elif risk_score >= 6.0:
                return 'HIGH'
            elif risk_score >= 4.0:
                return 'MEDIUM'
            elif risk_score >= 2.0:
                return 'LOW'
            else:
                return 'INFO'
    
    def get_assessment_summary(self, file_info: FileInfo) -> Dict[str, Any]:
        """Get comprehensive assessment summary with both methods if available"""
        result = self.assess_risk(file_info)
        
        if not result:
            return {"error": "No assessment available"}
        
        summary = {
            "file_path": file_info.path,
            "primary_method": result.primary_method,
            "primary_score": result.primary_result.risk_score,
            "primary_priority": result.primary_result.priority,
            "confidence": result.confidence_score,
            "recommendation": result.recommendation,
            "flags": result.flags
        }
        
        if result.secondary_result:
            summary.update({
                "secondary_method": result.secondary_method,
                "secondary_score": result.secondary_result.risk_score,
                "secondary_priority": result.secondary_result.priority,
                "score_difference": result.score_difference,
                "priority_agreement": result.priority_agreement
            })
        
        # Add method-specific details
        if isinstance(result.primary_result, FuzzyRiskResult):
            summary["fuzzy_details"] = {
                "confidence_interval": result.primary_result.confidence_interval,
                "membership_degrees": result.primary_result.membership_degrees,
                "component_scores": result.primary_result.component_scores
            }
        
        if isinstance(result.primary_result, RiskAssessment):
            summary["rule_based_details"] = {
                "component_scores": result.primary_result.component_scores,
                "reasoning": result.primary_result.reasoning
            }
        
        return summary
    
    def compare_methods(self, file_infos: List[FileInfo]) -> Dict[str, Any]:
        """Compare rule-based and fuzzy methods across multiple files"""
        if not self.rule_based_engine or not self.fuzzy_engine:
            return {"error": "Both engines required for comparison"}
        
        comparisons = []
        score_differences = []
        priority_agreements = 0
        
        for file_info in file_infos:
            if not file_info.vulnerabilities:
                continue
            
            rule_result = self.rule_based_engine.calculate_risk_assessment(file_info)
            fuzzy_result = self.fuzzy_engine.assess_risk(file_info)
            
            if rule_result and fuzzy_result:
                score_diff = abs(rule_result.risk_score - fuzzy_result.risk_score)
                priority_agree = rule_result.priority == fuzzy_result.priority
                
                comparisons.append({
                    "file": file_info.path,
                    "rule_based_score": rule_result.risk_score,
                    "fuzzy_score": fuzzy_result.risk_score,
                    "score_difference": score_diff,
                    "rule_based_priority": rule_result.priority,
                    "fuzzy_priority": fuzzy_result.priority,
                    "priority_agreement": priority_agree
                })
                
                score_differences.append(score_diff)
                if priority_agree:
                    priority_agreements += 1
        
        # Calculate summary statistics
        if score_differences:
            avg_score_diff = sum(score_differences) / len(score_differences)
            max_score_diff = max(score_differences)
            priority_agreement_rate = priority_agreements / len(comparisons)
        else:
            avg_score_diff = max_score_diff = priority_agreement_rate = 0
        
        return {
            "total_files": len(comparisons),
            "average_score_difference": round(avg_score_diff, 2),
            "maximum_score_difference": round(max_score_diff, 2),
            "priority_agreement_rate": round(priority_agreement_rate, 2),
            "detailed_comparisons": comparisons
        }
    
    def is_fuzzy_enabled(self) -> bool:
        """Check if fuzzy logic is enabled and available"""
        return (self.fuzzy_engine is not None and 
                self.config.get('fuzzy', {}).get('fuzzy_logic', {}).get('enabled', False))
    
    def is_rule_based_available(self) -> bool:
        """Check if rule-based engine is available"""
        return self.rule_based_engine is not None
    
    def reload_config(self):
        """Reload configuration and reinitialize engines"""
        logger.info("Reloading dual risk scoring configuration")
        self.config = self._load_dual_config()
        self._initialize_engines()


# Convenience functions for backward compatibility
def calculate_dual_risk_score(file_info: FileInfo, 
                            rule_config: str = "risk_scoring_config.yaml",
                            fuzzy_config: str = "fuzzy_risk_config.yaml") -> float:
    """Calculate risk score using dual engine system"""
    engine = DualRiskScoringEngine(rule_config, fuzzy_config)
    return engine.calculate_simple_risk_score(file_info)


def get_dual_priority(risk_score: float,
                     rule_config: str = "risk_scoring_config.yaml", 
                     fuzzy_config: str = "fuzzy_risk_config.yaml") -> str:
    """Get priority level using dual engine system"""
    engine = DualRiskScoringEngine(rule_config, fuzzy_config)
    return engine.get_priority_level(risk_score)
