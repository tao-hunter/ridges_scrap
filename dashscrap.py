import requests
from bs4 import BeautifulSoup
import json
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd

def setup_driver():
    """Setup Chrome driver with headless options"""
    chrome_options = Options()
    # chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except Exception as e:
        print(f"Error setting up Chrome driver: {e}")
        print("Please ensure Chrome and ChromeDriver are installed")
        return None

def scrape_agent_details(driver, address):
    """Scrape detailed information from individual agent page"""
    agent_url = f"https://www.ridges.ai/agent/{address}"
    
    try:
        print(f"Loading agent page: {agent_url}")
        driver.get(agent_url)
        
        # Wait for the page to load
        wait = WebDriverWait(driver, 15)
        time.sleep(3)  # Additional wait for dynamic content
        
        # Check if the button exists and click it if it does
        button_selector = "body > div.text-stone-950.antialiased > div > main > div > div > div.flex.flex-col.space-y-8.px-6.sm\\:px-8.lg\\:px-12.py-8 > div:nth-child(3) > div.flex.gap-4.items-center.flex-wrap > button:nth-child(2)"
        
        try:
            button = driver.find_element(By.CSS_SELECTOR, button_selector)
            print(f"Button found, clicking it...")
            button.click()
            time.sleep(20)  # Wait for any content changes after clicking
        except Exception as e:
            print(f"Button not found or couldn't click: {e}")
            print("Proceeding with scraping without clicking button...")
        
        # Use the specific CSS selector you provided for scraping details
        css_selector = "body > div.text-stone-950.antialiased > div > main > div > div > div.flex.flex-col.space-y-8.px-6.sm\\:px-8.lg\\:px-12.py-8 > div:nth-child(3) > div.grid.grid-cols-1.sm\\:grid-cols-2.gap-8.py-2 > div.space-y-4 > div > div.space-y-2"
        
        # Try to find the element using CSS selector
        try:
            element = driver.find_element(By.CSS_SELECTOR, css_selector)
            
            # Get all children elements and their text content
            children = element.find_elements(By.XPATH, "./*")
            
            agent_details = {}
            for i, child in enumerate(children):
                text_content = child.text.strip()
                if text_content:  # Only add non-empty content
                    # Extract key and value from text content
                    if '(' in text_content:
                        key = text_content[:text_content.find('(')].strip()
                        if 'Scored' in text_content:
                            score_start = text_content.find('Scored') + 7
                            score_end = text_content.find('%')
                            if score_end > score_start:
                                value = text_content[score_start:score_end+1]
                            else:
                                value = text_content
                        else:
                            value = text_content
                    else:
                        key = text_content
                        value = text_content
                    agent_details[key] = f"{value}"
            
            print(f"Found {len(agent_details)} detail elements with content")
            return agent_details
            
        except Exception as e:
            print(f"Could not find element with CSS selector: {e}")
            return {}
            
    except Exception as e:
        print(f"Error scraping agent details for {address}: {e}")
        return {}

def scrape_ridges_agents():
    """Scrape agent names and addresses from Ridges.AI"""
    url = "https://www.ridges.ai/explore?num_agents=100"
    
    driver = setup_driver()
    if not driver:
        return []
    
    try:
        print(f"Loading page: {url}")
        driver.get(url)
        
        # Wait for the page to load and content to appear
        wait = WebDriverWait(driver, 20)
        
        # Wait for the top-agents section to be present
        wait.until(EC.presence_of_element_located((By.ID, "top-agents")))
        
        # Give additional time for dynamic content to load
        time.sleep(5)
        
        # Get the page source after JavaScript execution
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Find the top-agents section
        top_agents_section = soup.find(id="top-agents")
        if not top_agents_section:
            print("Could not find top-agents section")
            return []
        
        # Find the third div child (as per your selector)
        third_div = top_agents_section.find_all('div', recursive=False)[2] if len(top_agents_section.find_all('div', recursive=False)) > 2 else None
        if not third_div:
            print("Could not find the third div child")
            return []
        
        # Extract agent data using the structure from your selectors
        agents = []
        seen_agents = set()  # Track unique agent combinations
        
        # Look for agent containers within the third div
        agent_containers = third_div.find_all('div', recursive=True)
        
        for container in agent_containers:
            # Check if this container has the structure we're looking for
            flex_container = container.find('div', class_='flex-1 min-w-0')
            if flex_container:
                # Look for the specific structure with flex items-start gap-2 mb-3
                target_div = flex_container.find('div', class_='flex items-start gap-2 mb-3')
                if target_div:
                    # Find the inner div that contains name and address
                    inner_div = target_div.find('div')
                    if inner_div:
                        # Extract name (h4 element)
                        name_elem = inner_div.find('h4')
                        name = name_elem.get_text(strip=True) if name_elem else "N/A"
                        
                        # Extract address (p element)
                        address_elem = inner_div.find('p')
                        address = address_elem.get_text(strip=True) if address_elem else "N/A"
                        
                        if name != "N/A" and address != "N/A":
                            # Create a unique identifier for this agent
                            agent_key = (name, address)
                            
                            # Only add if we haven't seen this agent before
                            if agent_key not in seen_agents:
                                seen_agents.add(agent_key)
                                
                                # Scrape detailed information from agent page
                                print(f"Scraping details for agent: {name}")
                                agent_details = scrape_agent_details(driver, address)
                                
                                # Create agent data with flattened details
                                agent_data = {
                                    'name': name,
                                    'address': address
                                }
                                
                                # Add each detail as a separate column
                                agent_data.update(agent_details)
                                
                                agents.append(agent_data)
                                
                                # Add a small delay between requests to be respectful
                                time.sleep(2)
        
        print(f"Found {len(agents)} unique agents with detailed information")
        return agents
        
    except Exception as e:
        print(f"Error during scraping: {e}")
        return []
    
    finally:
        driver.quit()

def save_to_json(agents, filename="ridges_agents.json"):
    """Save scraped data to JSON file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(agents, f, indent=2, ensure_ascii=False)
    print(f"Data saved to {filename}")

def save_to_csv(agents, filename="ridges_agents.csv"):
    """Save scraped data to CSV file"""
    df = pd.DataFrame(agents)
    df.to_csv(filename, index=False, encoding='utf-8')
    print(f"Data saved to {filename}")

def main():
    """Main function to run the scraper"""
    print("Starting Ridges.AI agent scraping with detailed information...")
    
    # Scrape the agents
    agents = scrape_ridges_agents()
    
    if agents:
        print(f"\nScraped {len(agents)} agents:")
        for i, agent in enumerate(agents[:3], 1):  # Show first 3 as preview
            print(f"{i}. {agent['name']} - {agent['address']}")
            
            # Show detail columns
            detail_keys = [key for key in agent.keys() if key.startswith('detail_')]
            print(f"   Detail columns found: {len(detail_keys)}")
            for key in detail_keys[:3]:  # Show first 3 details
                print(f"   - {key}: {agent[key][:100]}...")
        
        if len(agents) > 3:
            print(f"... and {len(agents) - 3} more")
        
        # Save data
        save_to_json(agents)
        save_to_csv(agents)
        
        print(f"\nTotal agents scraped: {len(agents)}")
    else:
        print("No agents were scraped. Please check the selectors or website structure.")

if __name__ == "__main__":
    main()
