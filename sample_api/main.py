import json, datetime, sys, os, requests, platform
import pandas as pd
from getpass import GetPassWarning

dir_path = os.path.dirname(os.path.realpath(__file__))

URI = "https://website/RestAPI/v1/"

_urlExtractions = URI + "Extractions/Extract"
_urlAuthToken = URI + "Authentication/RequestToken"
_urlExtrNotes = URI + "Extractions/ExtractWithNotes"

def read_json(title: str) -> dict:
    h = open(
        title,
    )
    json_object = json.load(h)
    h.close()
    return json_object

def timeNow() -> str:
    return str(datetime.datetime.strftime(datetime.datetime.now(), "%H:%M:%S") + " | ")

def download_data(startDate: str, endDate: str, user: str, password: str, priceField: str, verify_SSL: bool = True, timeout: int = 60):

    request_body = read_json(
        os.path.join(dir_path, "extdata", "request_template.json")
    )

    request_body["startDate"] = ( startDate + "T00:00:00.000Z" )
    request_body["endDate"] = ( endDate + "T23:59:59.999Z" )
    request_body["priceField"] = priceField

    try:
        print(timeNow() + "Request Authorization Token")
        token = getAuthToken(user, password, verify_SSL=verify_SSL)
        print(timeNow() + "Token Received")
    except GetPassWarning as e:
        print(timeNow() + e)

    try:
        print(timeNow() + "Request Data")
        response = getData(token, request_body, timeout, verify_SSL=verify_SSL)
        print(timeNow() + "Data Received")
    except GetPassWarning as e:
        print(timeNow() + e)

    contents = response["Contents"]

    df = create_output_dataframe(contents, priceField)

    return df

def getAuthToken(username: str = "", password: str = "", verify_SSL=False):

    _header = {}
    _header["Prefer"] = "respond-async"
    _header["Content-Type"] = "application/json; odata.metadata=minimal"
    _data = {"Credentials": {"Username" : username, "Password": password}}

    if verify_SSL:
        _resp = requests.post(_urlAuthToken, json=_data, headers=_header)
    else:
        _resp = requests.post(_urlAuthToken, json=_data, headers=_header, verify=False)

    if _resp.status_code != 200:
        print(timeNow() + "ERROR, get token failed with " + str(_resp.status_code))
        sys.exit(-1)
    else:
        _jResp = _resp.json()
        token = _jResp["value"]
        return token

def getData(token: str, body: dict, timeout: int = 60, verify_SSL: bool = False):

    _header = {}
    _header["Prefer"] = f"respond-async, wait={timeout}"
    _header["Content-Type"] = "application/json"
    _header["Authorization"] = "Token " + token

    if verify_SSL:
        _resp = requests.post(_urlExtrNotes, json=body, headers=_header)
    else:
        _resp = requests.post(_urlExtrNotes, json=body, headers=_header, verify=False)

    if _resp.status_code != 200:
        print(timeNow() + "ERROR, get data failed with " + str(_resp.status_code))
        sys.exit(-1)
    else:
        _jResp = _resp.json()
        return _jResp

def create_output_dataframe(contents: list, priceField: str):

    df = pd.json_normalize(json.loads(json.dumps(contents)))

    if "Trade Date" in df.columns:
        df["Trade Date"] = df["Trade Date"].apply(
            lambda x: pd.to_datetime(x, format="%Y-%m-%d")
        )

    if "RIC" in df.columns:
        df = df[["Trade Date","RIC", priceField]]
        df = df.pivot_table(
            values=priceField,
            index= df["Trade Date"].values,
            columns= df["RIC"].values,
            aggfunc="first"
        )
        df.reset_index(level=0, inplace=True)
        df = df.rename(columns={"index": "Trade Date"}, errors="raise")
        df = df.sort_values("Trade Date")
    
    return df