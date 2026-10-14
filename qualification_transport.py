"""One local-only forwarding worker per HTTP operation; never retries requests.

A reset/close ends only its own worker. Uses the same private MaaS TLS boundary,
router CA, explicit request identity and subscription policies as other trials.
"""
import importlib.util,json,subprocess,selectors,time,re,os
import http.client,ssl,socket
class Gateway(http.client.HTTPSConnection):
 def __init__(self):super().__init__('folsom-maas.apps.oberon.fm2aihpcsed.com',443,context=ssl.create_default_context(cafile=os.environ['FOLSOM_GATEWAY_CA_FILE']),timeout=40)
 def connect(self):
  raw=socket.create_connection(('127.0.0.1',self.local_port),self.timeout)
  self.sock=self._context.wrap_socket(raw,server_hostname=self.host)

def request(method,path,token=None,body=None,model_name=None,timeout=40):
 process=subprocess.Popen(['oc','--kubeconfig='+os.environ['FOLSOM_KUBECONFIG'],'port-forward','-n','openshift-ingress','service/maas-default-gateway-data-science-gateway-class',':443','--address=127.0.0.1'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,env=dict(os.environ,KUBECTL_PORT_FORWARD_WEBSOCKETS='false'))
 selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ);connection=None;port=None
 try:
  started=time.monotonic()
  while time.monotonic()-started<20:
   if process.poll() is not None:raise ConnectionError('forwarding startup failed')
   if not selector.select(timeout=.2):continue
   line=process.stdout.readline();match=re.search(r'Forwarding from 127\.0\.0\.1:(\d+) ->',line)
   if match:port=int(match.group(1));break
  if port is None:raise TimeoutError('forwarding startup timeout')
  connection=Gateway();connection.local_port=port;connection.timeout=timeout
  headers={'Content-Type':'application/json'}
  if token:headers['Authorization']='Bearer '+token
  if model_name:headers['X-Gateway-Model-Name']=model_name
  connection.request(method,path,body=json.dumps(body) if body is not None else None,headers=headers);response=connection.getresponse();raw=response.read();status=response.status
  try:data=json.loads(raw)
  except ValueError:data={'non_json_response':True}
  return status,data
 finally:
  if connection:connection.close()
  selector.close()
  if process.poll() is None:process.terminate()
  try:process.wait(timeout=5)
  except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
  process.stdout.close()

def close():pass
