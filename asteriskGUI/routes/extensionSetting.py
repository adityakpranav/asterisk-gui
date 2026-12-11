

# routes/extensionSetting.py

import asyncio
import json
from fastapi import APIRouter, Request
from schemas import AMICommandRequest, ExtensionCreateRequest, ExtensionModifyRequest, ExtensionDeleteRequest
from asterisk_worker import ami_manager
from amiCommandHelper import get_ami_command
from .syncCRUD import run_asterisk_sync 
from logger import logger
from config import TOKEN_USER

# Ensure router is instantiated at top of file if not already
router = APIRouter()

# --- CREATE EXTENSION ---
@router.post("/extension/create")
async def create_new_extension(payload: ExtensionCreateRequest, request: Request):
    try:
        
        numStart = int(payload.numStart)
        numEnd = payload.numEnd
        context = payload.dept.split("-")[0]
        all_response = {}
        if numEnd:
            # Bulk Extension Creation
            numEnd = int(numEnd)
            for eachNum in range(numStart,numEnd+1,1):
                
                # Update Extension PJSIP_wizard.conf
                
                command_payload = AMICommandRequest(
                    dc="N",
                    command={
                        "Action": "create_extension",
                        "Param": {
                            "context-template": payload.dept, 
                            "context": context,
                            "profile": str(eachNum)+"_"+context,
                            "extension": eachNum,                  
                            "password": payload.passwd,
                            "callerid": eachNum
                        }
                    }
                ) 

                # Check Extension Exist
                extension_state_response = await extension_state(context,eachNum)
                if(extension_state_response!=-1):
                    all_response[eachNum] = "Skipping! Extension already Exist"
                    continue
                
                each_response = await execute_ami_command(command_payload)
                all_response[eachNum] = each_response["output"]
                
                # Dialplan Update
                command_payload.command["Action"] = "create_dialplan"
                each_response = await execute_ami_command(command_payload)
                    
            print("all_response : ",all_response)
            print("Extension Created Successfully")
            
            command_payload.command["Action"] = "reload_pjsip"
            await execute_ami_command(command_payload)
            
            command_payload.command["Action"] = "reload_dialplan"
            await execute_ami_command(command_payload)

            # Sync data
            success, output = await run_asterisk_sync()
            return {"status": "success", "message": f"Extension from {numStart} to {eachNum} successfully created in PBX pool configuration context.","response":str(all_response),"sync":output}      
        else:

            # Check Extension Exist
            extension_state_response = await extension_state(context,numStart)
            print("file:extensionSettings fx:createExtension V:extension_state_response :::",extension_state_response)
            if(extension_state_response!=-1):
                if(extension_state_response==5):
                    return {"status": "error", "message": f"Extension {numStart} Skipping! Error in creation Contact Admin","response":str(all_response),"sync":"Skipped"}
                else:
                    return {"status": "error", "message": f"Extension {numStart} Skipping! Extension already Exist","response":str(all_response),"sync":"Skipped"}
            # Creation of 1 Extension
            command_payload = AMICommandRequest(
                dc="N",
                command={
                    "Action": "create_extension",
                    "Param": {
                        "context-template": payload.dept, 
                        "context": context,
                        "profile": str(numStart)+"_"+context,
                        "extension": numStart,                  
                        "password": payload.passwd,
                        "callerid": payload.callerid
                    }
                }
            ) 
            
            each_response = await execute_ami_command(command_payload)
            all_response[numStart] = each_response["output"]
            
            print("all_response : ",all_response)
            
            # Dialplan Update
            command_payload.command["Action"] = "create_dialplan"
            each_response = await execute_ami_command(command_payload)
            
            print("Extension Created Successfully")
            
            command_payload.command["Action"] = "reload_pjsip"
            await execute_ami_command(command_payload)
            
            command_payload.command["Action"] = "reload_dialplan"
            await execute_ami_command(command_payload)
            
            # Sync data
            success, output = await run_asterisk_sync()

            return {"status": "success", "message": f"Extension {numStart} successfully created in PBX pool configuration context.","response":str(all_response),"sync":output}
    except Exception as e:
        return {"status": "error", "message": f"Backend pipeline creation error exception: {str(e)}"}

# --- MODIFY EXTENSION ---
@router.post("/extension/modify")
async def modify_existing_extension(payload: ExtensionModifyRequest):    
    
    all_response = {}
    update_val = {}
    # payload parse
    try:
        
        num = int(payload.numStart)
        dept = payload.dept
        profile = str(payload.numStart)+"_"+payload.dept.split("-")[0]
        update_val["callerid"] = payload.callerid
        update_val["password"] = payload.passwd
        
    except Exception as e:
        return {"status": "error", "message": f"Backend pipeline creation error exception: {str(e)}"}

        
    try:
        for key, val in update_val.items():
            # Update available values ID
            if val:
                command_payload = AMICommandRequest(
                    dc="N",
                    command={
                        "Action": f"modify_extension_{key}",
                        "Param": {
                            "context-template": dept, 
                            "extension": num, 
                            "profile":profile,                 
                            key: val
                        }
                    }
                ) 
                
                each_response = await execute_ami_command(command_payload)
                all_response[key] = each_response["output"]
        
        print("all_response : ",all_response) 
        print("Extension Modified Successfully")
        
        # Reload PJSIP and Dialplan
        command_payload = AMICommandRequest(dc="N",command={"Action": "reload_pjsip","Param": {}}) 
        all_response["reload_pjsip"] = await execute_ami_command(command_payload)

        command_payload = AMICommandRequest(dc="N",command={"Action": "reload_dialplan","Param": {}}) 
        all_response["reload_dialplan"] = await execute_ami_command(command_payload)

        # Sync data
        success, output = await run_asterisk_sync()

        return {"status": "success", "message": f"Extension {num} successfully modified in Main Exchange configuration context.","response":str(all_response),"sync":output}    
    except Exception as e:
        return {"status": "error", "message": f"Backend pipeline creation error exception: {str(e)}"}


# --- DELETE EXTENSION ---
@router.post("/extension/delete")
async def delete_existing_extension(payload: ExtensionDeleteRequest):
    try:
        
        numStart = int(payload.numStart)
        numEnd = payload.numEnd
        context = payload.dept.split("-")[0]
        all_response = {}
        if numEnd=="":
            numEnd = numStart
        else:
            numEnd = int(numEnd)
            
        for eachNum in range(numStart,numEnd+1,1):
            
            profile = str(eachNum)+"_"+context
            try:
                # Dialplan Delete
                #command_payload.command["Action"] = "delete_dialplan"
                command_payload = AMICommandRequest(
                    dc="N",
                    command={
                        "Action": "get_dialplan",
                        "Param": {
                            "context": context
                            }
                        })
                
                each_response = await execute_ami_command(command_payload)
                match_line = find_extension_line(each_response["output"],eachNum)
                
                if match_line:
                    
                    print("Match Found!!",match_line)
                    # Dialplan Delete by Line in Extension.conf
                    command_payload = AMICommandRequest(
                        dc="N",
                        command={
                            "Action": "delete_dialplan_byline",
                            "Param": {
                                "context": context,
                                "profile":profile,
                                "line0": match_line["line0"],
                                "line1": match_line["line1"],
                                "line2": match_line["line2"]
                            }
                        }
                    ) 
                    
                    
                    each_response = await execute_ami_command(command_payload)
                    all_response[eachNum] = each_response["output"]                
                    print("Deleting pjsip_wizard")
                    # Extension Profile Delete by Extension
                    command_payload = AMICommandRequest(
                        dc="N",
                        command={
                            "Action": "delete_extension",
                            "Param": {
                                "context": context,
                                "profile":profile,
                                "extension": eachNum
                            }
                        }
                    )
                    
                    each_response = await execute_ami_command(command_payload)
                    all_response[eachNum] = each_response["output"] 
                    
                else:
                    all_response[eachNum] = f"No Matching Extension {eachNum} Found in Context {context}"
            except Exception as e:
                all_response[eachNum] = f"Error Deleting {eachNum}"
                print(f"Error Deleting {eachNum}",str(e))
                
        #print("all_response : ",all_response)
        print("Operation Complete")

        # Sync data
        success, output = await run_asterisk_sync()                
        return {"status": "success", "message": f"Extension from {numStart} to {eachNum} successfully deleted in PBX pool configuration context.","response":str(all_response),"sync":output}      
    except Exception as e:
        return {"status": "error", "message": f"Backend pipeline creation error exception: {str(e)}"}

    
    return command_payload

async def execute_ami_command(payload: AMICommandRequest):
    """
    Executes an ad-hoc custom AMI action payload directly against Asterisk.
    Returns the exact key-value string mapping returned by the core telephony engine.
    """
    try:

        if(payload.dc == "Y"):
            response = await ami_manager.send_action(payload.command)
        else:
            #print("payload.command['Action'] :",payload.command["Action"])
            cmd_check = get_ami_command(payload.command["Action"],payload.command["Param"])
            print("execute_ami_command : ", cmd_check)
            response = await ami_manager.send_action(cmd_check)
            
        # 2. Package response structure attributes dynamically
        # panoramisk responses contain internal .headers dictionary parameters
        print("response : ",type(response),response)

        try:
            return {"status": "success", "output": json.dumps(response.as_dict(), indent=4),"raw_output":response}
        except:
            return {"status": "success", "output": str(response),"raw_output":response}
            
    except Exception as e:
        print(f"AMI command execution failed: {e}")
        return {"status": "error", "output": f"Execution Error Exception Raised:\n{str(e)}"}


import re

def find_extension_line(text_data, user_extension):
    # Escape user input to handle any accidental regex special characters safely
    ext = re.escape(str(user_extension))
    
    # Construct the dynamic pattern using an f-string
    # \d{6} matches exactly 6 digits
    # Dial\( handles the literal parenthesis
    pattern = rf"Line-\d{{6}}-(?P<index>\d{{6}})='exten={ext},1,Dial\(PJSIP/{ext}"
    
    # Search the text
    match = re.search(pattern, text_data)
    line1 = match.group("index")
    if match:
        return {
            "full_match": match.group(0),
            "line0": int(line1)-1,
            "line1": int(line1),
            "line2": int(line1)+1
        }
    return None



async def extension_state(context,extension):
    '''    
    ## Output :
    ##    Status : -1 (not Exist) 
    ##              0 (Exist & Installed & Idle) 
    ##              1 (Exist & Installed & InUse) 
    ##              4 (Exist & Not Installed)
    ##              5 (Error)
    ## 
    # '''
    try:
        temp_command_payload = AMICommandRequest(
            dc="N",
            command={
                "Action": "extension_state",
                "Param": {
                    "context": context,
                    "extension":extension
                }
            }
        ) 
        
        tmp_response = await execute_ami_command(temp_command_payload)
        #print("tmp_response : ",tmp_response)
        #print("tmp_response['raw_output'].get('Status') : ",tmp_response["raw_output"].get("Status"))

        return int(tmp_response["raw_output"].get("Status"))
    except Exception as e:
        print(f"[ERROR] file:extensionSettings Fx:extension_state {e}")
        return 5
        #return {"status": "error","Status":"5", "output": f"Execution Error Exception Raised:\n{str(e)}"}

