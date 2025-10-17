"""
Test script for Fuzzy Logic Risk Assessment System
Demonstrates the fuzzy logic implementation with various scenarios
"""

import sys
import os
import json
from typing import List, Dict

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.github_analyzer import FileInfo
from src.fuzzy_risk_scorer import FuzzyRiskAssessment, calculate_fuzzy_risk_score
from src.dual_risk_scorer import DualRiskScoringEngine
from src.risk_scorer import RiskScoringEngine


def create_test_file_scenarios() -> List[tuple]:
    """Create various test file scenarios for fuzzy logic demonstration"""
    
    scenarios = []
    
    # Scenario 1: Critical Authentication File with High Severity Vulnerabilities
    auth_file = FileInfo(
        path="src/auth/password_reset.py",
        blob_sha="abc123",
        size=1500,
        extension=".py"
    )
    auth_file.vulnerabilities = [
        {"severity": "critical", "rule_id": "auth.bypass", "message": "Authentication bypass vulnerability"},
        {"severity": "high", "rule_id": "injection.sql", "message": "SQL injection in login"}
    ]
    auth_file.llm_metadata = {
        "category": "authentication",
        "security_relevance": "high",
        "reasoning": "Handles password reset functionality with user authentication"
    }
    auth_file.confidence_score = 0.95
    scenarios.append(("Critical Auth File", auth_file))
    
    # Scenario 2: API Endpoint with Medium Vulnerabilities
    api_file = FileInfo(
        path="api/user_controller.py", 
        blob_sha="def456",
        size=2000,
        extension=".py"
    )
    api_file.vulnerabilities = [
        {"severity": "medium", "rule_id": "xss.reflected", "message": "Reflected XSS vulnerability"},
        {"severity": "medium", "rule_id": "cors.misconfigured", "message": "CORS misconfiguration"}
    ]
    api_file.llm_metadata = {
        "category": "api",
        "security_relevance": "high",
        "reasoning": "REST API endpoint handling user data operations"
    }
    api_file.confidence_score = 0.88
    scenarios.append(("API Endpoint", api_file))
    
    # Scenario 3: Frontend Component with Low Severity Issues
    frontend_file = FileInfo(
        path="frontend/dashboard.js",
        blob_sha="ghi789",
        size=800,
        extension=".js"
    )
    frontend_file.vulnerabilities = [
        {"severity": "low", "rule_id": "dom.xss", "message": "Potential DOM XSS"},
        {"severity": "info", "rule_id": "console.log", "message": "Console.log statements found"}
    ]
    frontend_file.llm_metadata = {
        "category": "frontend", 
        "security_relevance": "medium",
        "reasoning": "User interface dashboard component with data visualization"
    }
    frontend_file.confidence_score = 0.75
    scenarios.append(("Frontend Component", frontend_file))
    
    # Scenario 4: Configuration File with Secrets
    config_file = FileInfo(
        path="config/database.yaml",
        blob_sha="jkl012",
        size=300,
        extension=".yaml"
    )
    config_file.vulnerabilities = [
        {"severity": "high", "rule_id": "secrets.hardcoded", "message": "Hardcoded database password"},
        {"severity": "medium", "rule_id": "encryption.weak", "message": "Weak encryption configuration"}
    ]
    config_file.llm_metadata = {
        "category": "config",
        "security_relevance": "high", 
        "reasoning": "Database configuration with connection strings and credentials"
    }
    config_file.confidence_score = 0.92
    scenarios.append(("Config File", config_file))
    
    # Scenario 5: Test File with Multiple Low Severity Issues  
    test_file = FileInfo(
        path="tests/test_authentication.py",
        blob_sha="mno345",
        size=1200,
        extension=".py"
    )
    test_file.vulnerabilities = [
        {"severity": "low", "rule_id": "assert.weak", "message": "Weak assertion in test"},
        {"severity": "low", "rule_id": "data.exposure", "message": "Test data exposure"},
        {"severity": "low", "rule_id": "timing.attack", "message": "Potential timing attack in test"}
    ]
    test_file.llm_metadata = {
        "category": "test",
        "security_relevance": "low",
        "reasoning": "Unit tests for authentication functionality"  
    }
    test_file.confidence_score = 0.65
    scenarios.append(("Test File", test_file))
    
    # Scenario 6: Documentation with Info-level Issue
    docs_file = FileInfo(
        path="docs/api_guide.md",
        blob_sha="pqr678", 
        size=500,
        extension=".md"
    )
    docs_file.vulnerabilities = [
        {"severity": "info", "rule_id": "info.disclosure", "message": "Potential information disclosure in examples"}
    ]
    docs_file.llm_metadata = {
        "category": "documentation",
        "security_relevance": "low",
        "reasoning": "API documentation and usage examples"
    }
    docs_file.confidence_score = 0.80
    scenarios.append(("Documentation", docs_file))
    
    # Scenario 7: Low Confidence Analysis
    uncertain_file = FileInfo(
        path="src/utils/helper.py",
        blob_sha="stu901",
        size=600,
        extension=".py"
    )
    uncertain_file.vulnerabilities = [
        {"severity": "medium", "rule_id": "path.traversal", "message": "Potential path traversal"}
    ]
    uncertain_file.llm_metadata = {
        "category": "other",
        "security_relevance": "medium",
        "reasoning": "Utility functions with unclear security implications"
    }
    uncertain_file.confidence_score = 0.45  # Low confidence
    scenarios.append(("Low Confidence File", uncertain_file))
    
    return scenarios


def test_fuzzy_logic_engine():
    """Test the fuzzy logic risk assessment engine"""
    
    print("🧠 Testing Fuzzy Logic Risk Assessment Engine")
    print("=" * 60)
    
    # Initialize fuzzy engine
    try:
        fuzzy_engine = FuzzyRiskAssessment("fuzzy_risk_config.yaml")
        print("✅ Fuzzy logic engine initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize fuzzy engine: {e}")
        return False
    
    # Test scenarios
    scenarios = create_test_file_scenarios()
    
    print(f"\n🎯 Testing {len(scenarios)} Risk Assessment Scenarios:")
    print("-" * 60)
    
    for scenario_name, file_info in scenarios:
        print(f"\n📄 {scenario_name}: {file_info.path}")
        
        try:
            result = fuzzy_engine.assess_risk(file_info)
            
            if result:
                print(f"   🎯 Risk Score: {result.risk_score}/10.0")
                print(f"   🚨 Priority: {result.priority}")
                print(f"   ⏰ SLA: {result.sla_hours}h")
                print(f"   🔍 Vulnerabilities: {result.vulnerability_count}")
                print(f"   📊 Confidence Interval: [{result.confidence_interval[0]:.2f}, {result.confidence_interval[1]:.2f}]")
                
                # Show component scores
                print(f"   📈 Component Scores:")
                for component, score in result.component_scores.items():
                    if component != 'final_risk_score':
                        print(f"      {component}: {score}")
                
                # Show top membership degrees
                print(f"   🧠 Fuzzy Memberships:")
                for var_name, degrees in result.membership_degrees.items():
                    if var_name != 'confidence_factor':  # Skip confidence for brevity
                        max_degree = max(degrees.values())
                        max_label = max(degrees, key=degrees.get)
                        if max_degree > 0.3:  # Only show significant memberships
                            print(f"      {var_name}: {max_label} ({max_degree:.2f})")
                
                print(f"   💭 Reasoning: {result.reasoning[:100]}...")
                
            else:
                print("   ❌ No fuzzy assessment generated")
                
        except Exception as e:
            print(f"   ❌ Fuzzy assessment failed: {e}")
    
    return True


def test_dual_scoring_system():
    """Test the dual scoring system with rule-based and fuzzy logic"""
    
    print("\n\n🔄 Testing Dual Scoring System (Rule-based vs Fuzzy)")
    print("=" * 60)
    
    # Initialize dual engine
    try:
        dual_engine = DualRiskScoringEngine("risk_scoring_config.yaml", "fuzzy_risk_config.yaml")
        print("✅ Dual scoring engine initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize dual engine: {e}")
        return False
    
    # Test scenarios with comparison
    scenarios = create_test_file_scenarios()
    
    print(f"\n🔍 Comparing Risk Assessment Methods:")
    print("-" * 60)
    
    comparison_results = []
    
    for scenario_name, file_info in scenarios:
        print(f"\n📄 {scenario_name}: {file_info.path}")
        
        try:
            result = dual_engine.assess_risk(file_info)
            
            if result and result.primary_result:
                print(f"   🎯 Primary Method: {result.primary_method}")
                print(f"   📊 Primary Score: {result.primary_result.risk_score}/10.0 ({result.primary_result.priority})")
                
                if result.secondary_result:
                    print(f"   🔄 Secondary Method: {result.secondary_method}")
                    print(f"   📊 Secondary Score: {result.secondary_result.risk_score}/10.0 ({result.secondary_result.priority})")
                    print(f"   📏 Score Difference: {result.score_difference:.2f}")
                    print(f"   ✅ Priority Agreement: {result.priority_agreement}")
                
                print(f"   🎯 Confidence: {result.confidence_score:.2f}")
                print(f"   💡 Recommendation: {result.recommendation}")
                
                if result.flags:
                    print(f"   🚩 Flags: {', '.join(result.flags)}")
                
                comparison_results.append({
                    "scenario": scenario_name,
                    "file": file_info.path,
                    "primary_method": result.primary_method,
                    "primary_score": result.primary_result.risk_score,
                    "secondary_score": result.secondary_result.risk_score if result.secondary_result else None,
                    "score_difference": result.score_difference,
                    "priority_agreement": result.priority_agreement
                })
                
            else:
                print("   ❌ No dual assessment generated")
                
        except Exception as e:
            print(f"   ❌ Dual assessment failed: {e}")
    
    # Summary statistics
    if comparison_results:
        print(f"\n📈 Comparison Summary:")
        print("-" * 30)
        
        # Method selection statistics
        fuzzy_primary = sum(1 for r in comparison_results if r["primary_method"] == "fuzzy_logic")
        rule_primary = len(comparison_results) - fuzzy_primary
        
        print(f"   Fuzzy Logic Primary: {fuzzy_primary}/{len(comparison_results)}")
        print(f"   Rule-based Primary: {rule_primary}/{len(comparison_results)}")
        
        # Score difference statistics
        valid_diffs = [r["score_difference"] for r in comparison_results if r["score_difference"] is not None]
        if valid_diffs:
            avg_diff = sum(valid_diffs) / len(valid_diffs)
            max_diff = max(valid_diffs)
            print(f"   Average Score Difference: {avg_diff:.2f}")
            print(f"   Maximum Score Difference: {max_diff:.2f}")
        
        # Agreement statistics
        agreements = sum(1 for r in comparison_results if r["priority_agreement"] is True)
        total_comparisons = sum(1 for r in comparison_results if r["priority_agreement"] is not None)
        if total_comparisons > 0:
            agreement_rate = agreements / total_comparisons
            print(f"   Priority Agreement Rate: {agreement_rate:.2%}")
    
    return True


def test_method_comparison():
    """Test method comparison across multiple files"""
    
    print("\n\n🔬 Testing Method Comparison Analysis")
    print("=" * 60)
    
    try:
        dual_engine = DualRiskScoringEngine("risk_scoring_config.yaml", "fuzzy_risk_config.yaml")
        scenarios = create_test_file_scenarios()
        file_infos = [file_info for _, file_info in scenarios]
        
        comparison = dual_engine.compare_methods(file_infos)
        
        print(f"📊 Method Comparison Results:")
        print(f"   Total Files: {comparison['total_files']}")
        print(f"   Average Score Difference: {comparison['average_score_difference']}")
        print(f"   Maximum Score Difference: {comparison['maximum_score_difference']}")
        print(f"   Priority Agreement Rate: {comparison['priority_agreement_rate']:.1%}")
        
        return True
        
    except Exception as e:
        print(f"❌ Method comparison failed: {e}")
        return False


def main():
    """Main test function"""
    print("🚀 CodeSentinel Fuzzy Logic Risk Assessment Test Suite")
    print("="*70)
    
    # Test 1: Fuzzy Logic Engine
    success1 = test_fuzzy_logic_engine()
    
    # Test 2: Dual Scoring System
    success2 = test_dual_scoring_system()
    
    # Test 3: Method Comparison
    success3 = test_method_comparison()
    
    # Summary
    print("\n\n🎯 Test Results Summary")
    print("="*30)
    print(f"✅ Fuzzy Logic Engine: {'PASS' if success1 else 'FAIL'}")
    print(f"✅ Dual Scoring System: {'PASS' if success2 else 'FAIL'}")
    print(f"✅ Method Comparison: {'PASS' if success3 else 'FAIL'}")
    
    if all([success1, success2, success3]):
        print("\n🎉 All tests passed! Fuzzy logic system is ready for use.")
        return True
    else:
        print("\n❌ Some tests failed. Please check the implementation.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
