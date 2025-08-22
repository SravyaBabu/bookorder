import requests
import json
import time 
import argparse

#-----------Supports command-line parameter --qty to set quantity (default: 10 BTC).------------#
parser = argparse.ArgumentParser()
parser.add_argument('--qty', type=float, default=10)
args = parser.parse_args()
#----------------------------------------------------------------#



#-------------Simulates exchange rate limiting:-------------------#

lastcall_dict = {
    'coinbase': 0, 
    'gemini': 0
}

lt_delay = 2

def ratelimit_enforce(exchange_name):

    now = time.time()
    lastcall_time = now - lastcall_dict[exchange_name]

    if lastcall_time < lt_delay:
        wait_time = lt_delay - lastcall_time
        print(f"Waiting {wait_time:.2f} seconds before calling {exchange_name} exchange")
        time.sleep(wait_time)

    lastcall_dict[exchange_name] = time.time()
#------------------------------------------------------#

#-------------Calculates execution prices:-------------------#
def calc_exe_cost(orders, quantity):
    balance_quant = quantity
    total = 0

    for i in orders:
        price, size = i

        if balance_quant <= 0:
            break

        purchase_quant = min(balance_quant, size)

        amount_for_order = purchase_quant * price
        total = total + amount_for_order

        balance_quant = balance_quant - purchase_quant
    return total

def calculate_execution_value(orders, quantity):
    balance_quant = quantity
    total = 0
    
    for i in orders:
        price, size = i
        if balance_quant <= 0:
            break

        purchase_quant = min(balance_quant, size)
        total = total + purchase_quant * price
        balance_quant = balance_quant - purchase_quant

    return total
#------------------------------------------------------#


#------------------Parses the order book responses and normalizes them into two lists:-------------#
def parse_gemini(r_data):

    bids =[]
    asks =[]

    gemini_bids = r_data.get("bids",[]) #bids = [{'price': '112421.13', 'amount': '0.00098467', 'timestamp': '1755808061'},{}]
    gemini_asks = r_data.get("asks",[]) #asks = [{'price': '112421.13', 'amount': '0.00098467', 'timestamp': '1755808061'},{}]

    for i in gemini_bids:
        price = float(i['price'])
        size = float(i['amount'])
        bids.append([price,size])

    for j in gemini_asks:
        price = float(j['price'])
        size = float(j['amount'])
        asks.append([price, size])

    return bids, asks


def parse_coinbase(r_data):

    bids =[]
    asks = []

    coinbase_bids = r_data.get("bids",[]) #bids = [["112239.27","0.00892288",2],["112237.96","0.0890964",1]]
    coinbase_asks = r_data.get("asks",[]) #asks=[["112231.86","0.04453569",1],["112230.27","0.08910251",1]]

    for i in coinbase_bids:
        price = float(i[0])
        size = float(i[1])
        bids.append([price,size])
    for i in coinbase_asks:
        price = float(i[0])
        size = float(i[1])
        asks.append([price,size])
    return bids,asks

#--------------------------------------------------------------------#

try:

     # Coinbase
    # print("Loading Coinbase order book")
    ratelimit_enforce('coinbase')
    coinbase_response = requests.get("https://api.exchange.coinbase.com/products/BTC-USD/book?level=2")

    # Gemini
    # print("Loading Gemini order book")
    ratelimit_enforce('gemini')
    gemini_response = requests.get("https://api.gemini.com/v1/book/BTCUSD")

    if coinbase_response.status_code == 200 and gemini_response.status_code == 200:
        coinbase_data = coinbase_response.json()
        gemini_data = gemini_response.json()

        coinbase_bids, coinbase_asks = parse_coinbase(coinbase_data)
        gemini_bids, gemini_asks = parse_gemini(gemini_data)
        
        combine_asks = coinbase_asks + gemini_asks #collab
        combine_bids = coinbase_bids + gemini_bids

        # sorting
        combine_asks_sorted = sorted(combine_asks) # cheapest first
        combine_bids_sorted = sorted(combine_bids, reverse=True) #lowert 
        
        #TEST DATA #
        quantity_to_buy = args.qty
        quantity_to_sell = args.qty

        total_cost_to_buy = calc_exe_cost(combine_asks_sorted, quantity_to_buy)
        total_revenue_from_sell = calc_exe_cost(combine_bids_sorted, quantity_to_sell)

#-----------------Prints the output in this format:To buy 10 BTC:  To sell 10 BTC:---------------#

        # print("---------Result-----------")
        print(f"To buy {quantity_to_buy} BTC: ${total_cost_to_buy:,.2f}")
        print(f"To sell {quantity_to_sell} BTC: ${total_revenue_from_sell:,.2f}")
        # print("--------------------------")
#------------------------------------------------------------------------------------------#
    else:
        print(f"Error: Coinbase status: {coinbase_response.status_code}, Gemini status: {gemini_response.status_code}")
        
except requests.exceptions.RequestException as e:
    print(f"error occurred: {e}")



# # testing
# try:
#     print("Loading Coinbase order book")
#     ratelimit_enforce('coinbase') #trigger the wait
#     coinbase_response_again = requests.get("https://api.exchange.coinbase.com/products/BTC-USD/book?level=2")
#     print("Successfully called Coinbase again.")
#     print("Loading Gemini order book")
#     ratelimit_enforce('gemini') # trigger the wait
#     gemini_response_again = requests.get("https://api.gemini.com/v1/book/BTCUSD")
#     print("Successfully called Gemini again.")
# except requests.exceptions.RequestException as e:
#     print(f"An error occurred: {e}")




