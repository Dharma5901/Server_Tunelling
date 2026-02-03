import socket
import paho.mqtt.client as mqtt
import os
import json
import logging
import time
import threading
import sys


root_path = os.path.dirname(os.path.abspath(__file__)) + '/'
print(root_path)
#root_path = '/home/katomaran/Desktop/VideoAnalytics/ITE/Production/Reverse_SSH/'
global thread_stop
thread_stop = False
with open(root_path + "config.json") as file:
    config = json.load(file)
if not os.path.exists(root_path + config["settings"]["log_path"]):
    os.system("mkdir {}".format(root_path + config["settings"]["log_path"]))
logging.basicConfig(filename=root_path + config['settings']['log_path'] + '/' + "reverse_ssh_restarter.log",
                    level=logging.DEBUG, datefmt='%d-%b-%y %H:%M:%S',
                    format='%(asctime)s - %(message)s')

client = mqtt.Client()



def is_connected(hostname="www.google.com"):
    try:
        # see if we can resolve the host name -- tells us if there is
        # a DNS listening
        host = socket.gethostbyname(hostname)
        # connect to the host -- tells us if the host is actually
        # reachable
        s = socket.create_connection((host, 80), 2)
        s.close()
        return True
    except:
        return False

device_serialId = config["settings"]["device_id"]


def mosquitto():
    try:
        client.on_connect = on_connect
        client.on_message = on_message
        client.on_publish = on_publish
        client.on_disconnect = on_disconnect
        client.username_pw_set(username=config["settings"]["username"],
                               password=config["settings"]["password"])
        client.connect(config["settings"]["host"], config["settings"]["port"])
        try:
            t1 = threading.Thread(target=ping)
            t1.start()
            client.loop_forever()
        except KeyboardInterrupt:
            global thread_stop
            thread_stop = not thread_stop
            #thread.stop()
            sys.exit(0)
    except KeyboardInterrupt:
        sys.exit(0)
        
    except Exception as e:
        logging.debug("Error - Mqtt mosquitto  : {}".format(e), 1)
        time.sleep(5)
        #mosquitto()
        

def on_connect(client, userdata, flags, rc):
    client.subscribe(config["settings"]["topic"])
    logging.debug(
        "MQTT is connected for the topic {} with the result code of {} ".format(config["settings"]["topic"], rc))


def on_disconnect(client, userdata, rc):
    if rc != 0:
        logging.info("Unexpected MQTT disconnection. Will auto-reconnect")

def on_publish(client, userdata, msg):
    print("Message Published...")

def service_request(msg, service_file):
    os.system("sudo systemctl {} {}".format(msg, service_file))
    logging.info("Executed this message({}) in this service file ({})".format(msg, service_file))


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload)
        data_keys = data.keys()
        if data['serial_id'] == '*':
            client.publish(config["settings"]["topic"], json.dumps({'serial_id': device_serialId,'condo':config['settings']['condo_name']}))
            logging.debug("Topic Received  :  {}".format(msg.topic))
            logging.debug("Message Received  :  {}".format(msg.payload))
        if "device" in data_keys:
            if data['serial_id'] == device_serialId or data["device"] == 'health_checkup':
                logging.info('health checkup status')
                client.publish(config["settings"]["topic"], json.dumps({'serial_id': device_serialId,'status':"alive"}))
        if data['serial_id'] == device_serialId:
            if 'ssh' in data_keys:
                service_request(data['ssh'], "reverse_ssh.service") 
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception as e:
        logging.debug("Error - Mqtt on_message  : {}".format(e), 1)

def ping():
    global thread_stop
    while True:
        client.publish(config["settings"]["topic"], json.dumps({'serial_id': device_serialId,'condo':config['settings']['condo_name']}))
        time.sleep(60)
        if thread_stop is True:
            break
        
            
            
            

def main():
    while True:
        if is_connected() is True:
            logging.debug("device id : {}".format(device_serialId))
            try:
                mosquitto()
            except KeyboardInterrupt:
                logging.info('Mqtt is Exiting')
                break
        else:
            logging.info('No internet')
            time.sleep(1)
            


# Main function
if __name__ == "__main__":
    main()
