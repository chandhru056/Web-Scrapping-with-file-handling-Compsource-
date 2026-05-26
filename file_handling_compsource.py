import logging
import requests
import json
import os
import re
from bs4 import BeautifulSoup
from datetime import datetime

INPUT_FILE = "input.txt"
identification_file = 'identification.txt'
output = "output.txt"
not_found = "not found.txt"
error = "error.txt"

def log_info_and_console(message: str):
    print(f'INFO : {message}')
    logging.info(f'INFO : {message}')

def log_error_and_console(message: str):
    print(f'ERROR : {message}')
    logging.error(f'ERROR : {message}')
    
    
def read_inputs():  
    with open(INPUT_FILE, "r") as f:
        input_lines = f.readlines()
        
    return input_lines
    
def  create_output_file():
    if not os.path.exists(output):
        with open(output, "a") as output_file:
            output_file.write("ID\tMPN\tPRICE\tSTOCK\tProduct URL\n")
            
def create_not_found_file():
    if not os.path.exists(not_found):
        with open(not_found, "w") as f:
            f.write("ID\tMPN\tREASON\n")
            
def create_error_file():
    if not os.path.exists(error):
        with open(error, "w") as f:
            f.write("ID\tMPN\tERROR\n")
        

def update_identification_value(id: str):
    with open(identification_file, "a") as file:
        file.write(f"{id}\t{datetime.now()}\n") 
        
def get_identification_value():
    log_info_and_console(f"Opening Identification file {identification_file}")
    if not os.path.exists(identification_file):
        return None
       
    with open(identification_file, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()
            if lines:
                return lines[-1].split("\t")[0]            
    return None       

        
def extract_data(mpn : str):
    
    data = {"price": "na", "stock": "na", "Product URL": "na"}
    
    try:
        price = "na"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36'}
        
        responce = requests.get(f'https://www.compsource.com/buy/{mpn}',headers = headers)
        
        if responce.status_code != 200:
            log_error_and_console(f'Error : {responce.status_code}')
            
        if responce.status_code == 200:
            soup = BeautifulSoup(responce.content, 'html.parser')
            
            #Price
            price_tag = soup.select_one("p.hidden-xs.hidden-sm.price")

            price_text = price_tag.get_text(strip=True) if price_tag else ""

            clean_price = re.sub(r"[^\d.]", "", price_text)

            if clean_price:
                result = clean_price
            else:
                call_tag = soup.find("b", style="color:red")
                result = "Call" if call_tag else "na"

            data["price"] = result
            
            #Stock
            availability_label = soup.find("b", string=re.compile("Availability", re.IGNORECASE))

            if availability_label:

                next_text = availability_label.next_sibling

                if next_text and next_text.strip():
                    stock_number = re.search(r'\d+', next_text)
                    if stock_number:
                        data["stock"] = "In Stock " 
                    else:
                        next_b = availability_label.find_next("b")
                        if next_b:
                            data["stock"] = next_b.get_text(strip=True)
                        else:
                            data["stock"] = "na"
                else:
                    next_b = availability_label.find_next("b")
                    if next_b:
                        data["stock"] = next_b.get_text(strip=True)
                    else:
                        data["stock"] = "na"
            else:
                data["stock"] = "na"
                            
            #Product URL
            meta_tag = soup.select_one('meta[property="og:url"]')
            
            if data["price"] == "na":
                data["Product URL"] = "NOT FOUND"
            elif data["price"] == "Call":
                data["Product URL"] = "NOT FOUND"
            else:
                data["Product URL"] = meta_tag["content"] if meta_tag else "NOT FOUND"
                        
        return data
        
    except Exception as e:
        log_error_and_console(f'Error : {e}')
        return "BLOCKED"
    
def get_file_count(file_path, has_header=True):
    if not os.path.exists(file_path):
        return 0
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = [line for line in f.readlines() if line.strip()]
            if has_header:
                return (len(lines) - 1) 
            else:
                return len(lines)
    except:
        return 0
    
def main():
    start_time = datetime.now()
    try:
        logging.basicConfig(filename='app.log', level=logging.INFO,
                            format='%(asctime)s - %(levelname)s - %(message)s')
       
        log_info_and_console("STARTING FUNCTION")
        
        create_output_file()
        create_error_file()      
        
        last_id = get_identification_value()
        log_info_and_console(f"Last processed ID from identification file: {last_id}")
        
        inputs = read_inputs()
        total_input_count = len(inputs)
        for i,line in enumerate(inputs):
            log_info_and_console(f"################ Processing input {i+1} of {total_input_count} ################")
            id = line.split('\t')[0].strip()
            mpn = line.split('\t')[4].strip()
            
            # Resume logic
            if last_id:
                if last_id == line.split('\t')[0].strip():
                    last_id = None
                continue
             
            log_info_and_console(f"PROCESSING STRIKE ID : {id}")
            
            result = extract_data(mpn)
            
            if result == "BLOCKED":
                log_error_and_console("BLOCKED")

                with open(error, "a") as ef:
                    ef.write(f"{line.strip()}\tBLOCKED\n")

                update_identification_value(id)
                continue
                        
            price = result["price"]
            stock = result["stock"]
            Product_URL = result["Product URL"]
            
            log_info_and_console(f"PRICE IS : {price}")
            log_info_and_console(f"STOCK IS : {stock}")
            log_info_and_console(f"PRODUCT URL IS : {Product_URL}")

            if Product_URL == "NOT FOUND":
                with open(not_found, "a") as f:
                    f.write(f"{id}\t{mpn}\tNOT FOUND\n")
            else:
                with open(output, "a") as out:
                    out.write(f"{id}\t{mpn}\t{price}\t{stock}\t{Product_URL}\n")
                  
            update_identification_value(id)
                
    except Exception as e:
        log_error_and_console(f'Error : {e}')
        
    finally:
        end_time = datetime.now()
        duration = end_time - start_time

        total_inputs = len(read_inputs())
        output_count = get_file_count(output, has_header=True)
        error_count = get_file_count(error, has_header=True)
        not_found_count = get_file_count(not_found, has_header=False)

        log_info_and_console("################ PROCESSING SUMMARY ################")
        log_info_and_console(f"Total Inputs     : {total_inputs}")
        log_info_and_console(f"Total Output     : {output_count}")
        log_info_and_console(f"Total Errors     : {error_count}")
        log_info_and_console(f"Total Not Found  : {not_found_count}")
        log_info_and_console(f"Duration         : {duration}")
        log_info_and_console("####################################################")

        print("\n" + "="*60)
        print("CRAWLING COMPLETED - Check log files for details")
        print("="*60)

        log_info_and_console("ENDING FUNCTION")
        
if __name__ == "__main__":
    main()
    