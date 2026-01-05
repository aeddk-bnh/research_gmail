"""
Gmail Research Bot - Main Entry Point
Nghiên cứu khả năng phát hiện bot của Google

Usage:
    python main.py --mode single                    # Chạy 1 session test
    python main.py --mode batch --count 10          # Chạy 10 sessions
    python main.py --mode analyze                   # Phân tích kết quả
"""
import argparse
import logging
import json
import random
import os
from pathlib import Path
from dotenv import load_dotenv

from core.browser_factory import BrowserFactory
from modules.proxy_manager import ProxyManager
from modules.captcha_solver import CaptchaSolver
from modules.account_generator import GmailAccountGenerator

# Load environment variables
load_dotenv()


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('data/logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_fingerprints(file_path: str = "data/fingerprints.json"):
    """Load fingerprint database"""
    try:
        with open(file_path, 'r') as f:
            fingerprints = json.load(f)
        logger.info(f"Loaded {len(fingerprints)} fingerprints")
        return fingerprints
    except Exception as e:
        logger.error(f"Failed to load fingerprints: {e}")
        return []


def generate_account_data():
    """Generate random account data for testing"""
    first_names = ["John", "Sarah", "Michael", "Emma", "David", "Lisa", "James", "Anna"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis"]
    
    first_name = random.choice(first_names)
    last_name = random.choice(last_names)
    username = f"{first_name.lower()}{last_name.lower()}{random.randint(1000, 9999)}"
    password = f"Test@{random.randint(10000, 99999)}Pass"
    
    return {
        "first_name": first_name,
        "last_name": last_name,
        "username": username,
        "password": password
    }


def run_single_session(
    fingerprints, 
    proxy_manager=None, 
    captcha_solver=None,
    use_proxy=True
):
    """Chạy một session nghiên cứu"""
    logger.info("=" * 60)
    logger.info("Starting single research session")
    logger.info("=" * 60)
    
    # Setup
    browser_factory = BrowserFactory()
    
    # Get SMS API key from environment
    sms_api_key = os.getenv("SMS_ACTIVATE_API_KEY")
    if sms_api_key:
        logger.info("SMS service enabled for automatic phone verification")
    
    account_gen = GmailAccountGenerator(
        browser_factory=browser_factory,
        captcha_solver=captcha_solver,
        log_dir="data/logs",
        sms_api_key=sms_api_key
    )
    
    # Select random fingerprint
    fingerprint = random.choice(fingerprints) if fingerprints else {}
    logger.info(f"Using fingerprint: {fingerprint.get('id', 'default')}")
    
    # Select proxy
    proxy_config = None
    if use_proxy and proxy_manager:
        proxy_config = proxy_manager.get_random_proxy()
    
    # Generate account data
    account_data = generate_account_data()
    logger.info(f"Generated account: {account_data['username']}")
    
    try:
        # Run research session
        result = account_gen.run_research_session(
            fingerprint_config=fingerprint,
            proxy_config=proxy_config,
            account_data=account_data
        )
        
        logger.info("=" * 60)
        logger.info(f"Session Result: {result['result']}")
        logger.info(f"Session ID: {result['session_id']}")
        logger.info("=" * 60)
        
        return result
        
    finally:
        browser_factory.cleanup()


def run_batch_sessions(
    fingerprints, 
    count=10, 
    proxy_manager=None, 
    captcha_solver=None,
    use_proxy=True
):
    """Chạy nhiều sessions liên tiếp"""
    logger.info("=" * 60)
    logger.info(f"Starting batch research: {count} sessions")
    logger.info("=" * 60)
    
    results = []
    
    for i in range(count):
        logger.info(f"\n>>> Session {i+1}/{count}")
        
        try:
            result = run_single_session(
                fingerprints, 
                proxy_manager, 
                captcha_solver,
                use_proxy
            )
            results.append(result)
            
            # Delay between sessions
            if i < count - 1:
                import time
                delay = random.randint(30, 60)
                logger.info(f"Waiting {delay}s before next session...")
                time.sleep(delay)
                
        except Exception as e:
            logger.error(f"Session {i+1} failed: {e}")
            continue
    
    logger.info("=" * 60)
    logger.info(f"Batch complete: {len(results)}/{count} sessions finished")
    logger.info("=" * 60)
    
    return results


def analyze_results():
    """Phân tích kết quả từ các sessions đã chạy"""
    logger.info("=" * 60)
    logger.info("Analyzing research results")
    logger.info("=" * 60)
    
    browser_factory = BrowserFactory()
    account_gen = GmailAccountGenerator(
        browser_factory=browser_factory,
        log_dir="data/logs"
    )
    
    stats = account_gen.analyze_results(num_sessions=100)
    
    logger.info("\nRESEARCH STATISTICS:")
    logger.info(f"  Total Sessions Analyzed: {stats['total_sessions']}")
    logger.info(f"  Success Rate: {stats['success_rate']*100:.1f}%")
    logger.info(f"  reCAPTCHA v2 Rate: {stats['recaptcha_v2_rate']*100:.1f}%")
    logger.info(f"  Phone Verification Rate: {stats['phone_verification_rate']*100:.1f}%")
    logger.info(f"  Avg Page Load Time: {stats['avg_load_time']:.2f}s")
    
    # Save stats
    stats_file = Path("data/logs/statistics.json")
    with open(stats_file, 'w') as f:
        json.dump(stats, f, indent=2)
    logger.info(f"\nStatistics saved to {stats_file}")
    
    browser_factory.cleanup()
    return stats


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Gmail Research Bot')
    parser.add_argument(
        '--mode', 
        choices=['single', 'batch', 'analyze'],
        default='single',
        help='Operation mode'
    )
    parser.add_argument(
        '--count', 
        type=int, 
        default=10,
        help='Number of sessions for batch mode'
    )
    parser.add_argument(
        '--proxy-file',
        type=str,
        default='data/proxies.json',
        help='Path to proxy list JSON file (default: data/proxies.json)'
    )
    parser.add_argument(
        '--no-proxy',
        action='store_true',
        help='Disable proxy usage'
    )
    parser.add_argument(
        '--captcha-api-key',
        type=str,
        help='API key for captcha solving service'
    )
    parser.add_argument(
        '--captcha-service',
        type=str,
        default='2captcha',
        choices=['2captcha', 'anticaptcha', 'capsolver'],
        help='Captcha solving service'
    )
    
    args = parser.parse_args()
    
    logger.info("Gmail Research Bot Started")
    logger.info(f"Mode: {args.mode}")
    
    # Load fingerprints
    fingerprints = load_fingerprints()
    if not fingerprints:
        logger.warning("No fingerprints loaded, using defaults")
    
    # Setup proxy manager
    proxy_manager = None
    if not args.no_proxy:
        if args.proxy_file and Path(args.proxy_file).exists():
            proxy_manager = ProxyManager(args.proxy_file)
            logger.info(f"Proxy manager initialized with {proxy_manager.get_proxy_count()} proxies")
        else:
            logger.warning("No proxy file provided or file not found")
    
    # Setup captcha solver
    captcha_solver = None
    if args.captcha_api_key:
        captcha_solver = CaptchaSolver(
            api_key=args.captcha_api_key,
            service=args.captcha_service
        )
        balance = captcha_solver.get_balance()
        if balance:
            logger.info(f"Captcha solver initialized. Balance: ${balance}")
    
    # Execute based on mode
    try:
        if args.mode == 'single':
            run_single_session(
                fingerprints, 
                proxy_manager, 
                captcha_solver,
                use_proxy=not args.no_proxy
            )
        
        elif args.mode == 'batch':
            run_batch_sessions(
                fingerprints, 
                count=args.count,
                proxy_manager=proxy_manager,
                captcha_solver=captcha_solver,
                use_proxy=not args.no_proxy
            )
        
        elif args.mode == 'analyze':
            analyze_results()
    
    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
    
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
    
    finally:
        logger.info("Gmail Research Bot Stopped")


if __name__ == "__main__":
    main()
