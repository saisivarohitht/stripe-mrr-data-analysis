#!/usr/bin/env python3
"""
Robust Stripe Test Data Cleanup with Rate Limiting
=================================================
Safely deletes all test customers, subscriptions, products, prices, 
and test clocks with proper rate limit handling.
"""

import stripe
import os
from dotenv import load_dotenv
import time
import random

# Load environment variables
load_dotenv()

# Set up Stripe using StripeClient with v1 namespace
client = stripe.StripeClient(api_key=os.getenv('STRIPE_TEST_SECRET_KEY'))

class RobustCleanupHandler:
    """
    Handles cleanup operations with exponential backoff rate limiting.
    """
    
    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.operations_count = 0
        self.failures = []
        
    def calculate_delay(self, attempt: int) -> float:
        """Calculate exponential backoff delay with jitter."""
        exponential_delay = self.base_delay * (2 ** attempt)
        jitter = exponential_delay * 0.25 * (random.random() * 2 - 1)
        return max(0.1, min(exponential_delay + jitter, 30.0))
    
    def safe_delete(self, operation_func, item_id: str, item_type: str):
        """
        Safely delete a Stripe resource with rate limiting.
        """
        self.operations_count += 1
        
        for attempt in range(self.max_retries + 1):
            try:
                # Small delay between operations
                time.sleep(0.2)
                
                result = operation_func(item_id)
                return result
                
            except stripe.error.RateLimitError as e:
                if attempt >= self.max_retries:
                    error_msg = f"Rate limit exceeded for {item_type} {item_id} after {self.max_retries} retries"
                    self.failures.append(error_msg)
                    print(f"    ❌ {error_msg}")
                    return None
                
                delay = self.calculate_delay(attempt)
                print(f"    ⚠️  Rate limit hit deleting {item_type} {item_id} (attempt {attempt + 1})")
                print(f"    ⏳ Waiting {delay:.1f} seconds...")
                time.sleep(delay)
                continue
                
            except stripe.error.InvalidRequestError as e:
                if "No such" in str(e) or "does not exist" in str(e):
                    print(f"    ℹ️  {item_type} {item_id} already deleted or doesn't exist")
                    return None
                else:
                    error_msg = f"Invalid request deleting {item_type} {item_id}: {e}"
                    self.failures.append(error_msg)
                    print(f"    ❌ {error_msg}")
                    return None
                    
            except Exception as e:
                error_msg = f"Error deleting {item_type} {item_id}: {e}"
                self.failures.append(error_msg)
                print(f"    ❌ {error_msg}")
                return None
        
        return None
    
    def batch_delay(self, count: int):
        """Add delay for batch operations."""
        if count > 0 and count % 10 == 0:
            delay = min(3.0, 0.2 * count)
            print(f"    ⏳ Batch pause after {count} operations: {delay:.1f}s")
            time.sleep(delay)
    
    def print_summary(self):
        """Print cleanup operation summary."""
        print(f"\n📊 Cleanup Summary:")
        print(f"   • Total operations: {self.operations_count}")
        print(f"   • Failures: {len(self.failures)}")
        
        if self.failures:
            print(f"\n⚠️  Failures encountered:")
            for failure in self.failures[:10]:  # Show first 10 failures
                print(f"   • {failure}")
            if len(self.failures) > 10:
                print(f"   • ... and {len(self.failures) - 10} more")


def robust_cleanup_all_test_data():
    """
    Comprehensive cleanup of all Stripe test data with robust rate limiting.
    """
    
    print("🧹 Starting Robust Stripe Test Data Cleanup")
    print("=" * 50)
    
    cleanup_handler = RobustCleanupHandler()
    
    try:
        # Step 1: Delete all customers (this also cancels subscriptions)
        print("\n👥 Deleting all test customers...")
        
        customers = client.v1.customers.list({"limit": 100})
        customer_count = len(customers.data)
        
        if customer_count == 0:
            print("    ✅ No customers found")
        else:
            print(f"    📋 Found {customer_count} customers to delete")
            
            for i, customer in enumerate(customers.data, 1):
                print(f"    🗑️  [{i}/{customer_count}] Deleting customer: {customer.name or customer.id}")
                cleanup_handler.safe_delete(
                    client.v1.customers.delete,
                    customer.id,
                    "customer"
                )
                cleanup_handler.batch_delay(i)
        
        # Step 2: First archive all prices (required before product deletion)
        print("\n� Archiving all prices...")
        
        prices = client.v1.prices.list({"limit": 100})
        price_count = len(prices.data)
        
        if price_count == 0:
            print("    ✅ No prices found")
        else:
            print(f"    📋 Found {price_count} prices to archive")
            
            for i, price in enumerate(prices.data, 1):
                print(f"    � [{i}/{price_count}] Archiving price: {price.nickname or price.id}")
                
                # Prices can't be deleted, only archived
                try:
                    time.sleep(0.1)
                    client.v1.prices.update(price.id, {"active": False})
                    print(f"    ✅ Price {price.id} archived")
                except Exception as e:
                    cleanup_handler.failures.append(f"Failed to archive price {price.id}: {e}")
                    print(f"    ❌ Failed to archive price {price.id}: {e}")
                
                cleanup_handler.batch_delay(i)
        
        # Step 3: Now delete all products (should work since prices are archived)
        print("\n� Deleting all test products...")
        
        products = client.v1.products.list({"limit": 100})
        product_count = len(products.data)
        
        if product_count == 0:
            print("    ✅ No products found")
        else:
            print(f"    📋 Found {product_count} products to delete")
            
            for i, product in enumerate(products.data, 1):
                print(f"    🗑️  [{i}/{product_count}] Deleting product: {product.name}")
                cleanup_handler.safe_delete(
                    client.v1.products.delete,
                    product.id,
                    "product"
                )
                cleanup_handler.batch_delay(i)
        
        # Step 4: Delete all test clocks
        print("\n⏰ Deleting all test clocks...")
        
        test_clocks = client.v1.test_helpers.test_clocks.list({"limit": 100})
        clock_count = len(test_clocks.data)
        
        if clock_count == 0:
            print("    ✅ No test clocks found")
        else:
            print(f"    📋 Found {clock_count} test clocks to delete")
            
            for i, test_clock in enumerate(test_clocks.data, 1):
                print(f"    🗑️  [{i}/{clock_count}] Deleting test clock: {test_clock.name or test_clock.id}")
                cleanup_handler.safe_delete(
                    client.v1.test_helpers.test_clocks.delete,
                    test_clock.id,
                    "test clock"
                )
                cleanup_handler.batch_delay(i)
        
        # Step 5: Verify cleanup by checking remaining resources
        print("\n🔍 Verifying cleanup completion...")
        
        # Check customers
        remaining_customers = client.v1.customers.list({"limit": 10})
        print(f"    👥 Remaining customers: {len(remaining_customers.data)}")
        
        # Check products
        remaining_products = client.v1.products.list({"limit": 10})
        print(f"    📦 Remaining products: {len(remaining_products.data)}")
        
        # Check test clocks
        remaining_clocks = client.v1.test_helpers.test_clocks.list({"limit": 10})
        print(f"    ⏰ Remaining test clocks: {len(remaining_clocks.data)}")
        
        # Check active prices
        remaining_active_prices = client.v1.prices.list({"active": True, "limit": 10})
        print(f"    💰 Remaining active prices: {len(remaining_active_prices.data)}")
        
        cleanup_handler.print_summary()
        
        if (len(remaining_customers.data) == 0 and 
            len(remaining_products.data) == 0 and 
            len(remaining_clocks.data) == 0 and 
            len(remaining_active_prices.data) == 0):
            
            print("\n✅ Complete cleanup successful!")
            print("🎯 Stripe test environment is now clean and ready for new data generation")
        else:
            print("\n⚠️  Partial cleanup completed - some resources may remain")
            print("    This is normal if there were rate limit issues or protected resources")
    
    except Exception as e:
        print(f"\n❌ Critical error during cleanup: {e}")
        cleanup_handler.print_summary()
        raise


def quick_audit():
    """
    Quick audit of current Stripe test data.
    """
    print("\n📊 Quick Audit of Current Test Data")
    print("=" * 40)
    
    try:
        customers = client.v1.customers.list({"limit": 10})
        products = client.v1.products.list({"limit": 10})
        test_clocks = client.v1.test_helpers.test_clocks.list({"limit": 10})
        prices = client.v1.prices.list({"active": True, "limit": 10})
        
        print(f"👥 Customers: {len(customers.data)}")
        print(f"📦 Products: {len(products.data)}")
        print(f"💰 Active Prices: {len(prices.data)}")
        print(f"⏰ Test Clocks: {len(test_clocks.data)}")
        
        if len(customers.data) > 0:
            print(f"\n📋 Sample customers:")
            for customer in customers.data[:5]:
                print(f"   • {customer.name or 'Unnamed'} ({customer.id})")
                
        if len(test_clocks.data) > 0:
            print(f"\n🕐 Test clocks:")
            for clock in test_clocks.data:
                from datetime import datetime
                frozen_time = datetime.fromtimestamp(clock.frozen_time).strftime('%Y-%m-%d %H:%M')
                print(f"   • {clock.name or 'Unnamed'} - Frozen at: {frozen_time}")
        
    except Exception as e:
        print(f"❌ Error during audit: {e}")


if __name__ == "__main__":
    print("🧹 Robust Stripe Test Data Cleanup Tool")
    print("=" * 50)
    
    # Show current state
    quick_audit()
    
    # Ask for confirmation
    print("\n⚠️  This will delete ALL test customers, products, prices, and test clocks!")
    confirm = input("Are you sure you want to proceed? (yes/no): ")
    
    if confirm.lower() in ['yes', 'y']:
        robust_cleanup_all_test_data()
    else:
        print("❌ Cleanup cancelled by user")
