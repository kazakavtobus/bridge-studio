// Process-specific Windows WASAPI loopback, raw stereo 44100 Hz PCM16 on stdout.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <mmdeviceapi.h>
#include <audioclient.h>
#include <audioclientactivationparams.h>
#include <wrl.h>
#include <wrl/implements.h>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <fcntl.h>
#include <io.h>
using namespace Microsoft::WRL;
class Completion : public RuntimeClass<RuntimeClassFlags<ClassicCom>, FtmBase, IActivateAudioInterfaceCompletionHandler> {
public:
 HANDLE ready=CreateEventW(nullptr,TRUE,FALSE,nullptr);
 HRESULT result=E_FAIL;
 ComPtr<IAudioClient> client;
 ~Completion(){if(ready)CloseHandle(ready);}
 STDMETHOD(ActivateCompleted)(IActivateAudioInterfaceAsyncOperation* op) override {
  ComPtr<IUnknown> obj; HRESULT activation=E_FAIL;
  result=op->GetActivateResult(&activation,obj.GetAddressOf());
  if(SUCCEEDED(result))result=activation;
  if(SUCCEEDED(result))result=obj.As(&client);
  SetEvent(ready);return S_OK;
 }
};
int fail(const char* label,HRESULT hr){fprintf(stderr,"%s: 0x%08lx\n",label,(unsigned long)hr);return 2;}
#define CHECK(x) do{HRESULT hr=(x);if(FAILED(hr))return fail(#x,hr);}while(0)
int main(int argc,char** argv){
 if(argc!=3)return 1;
 DWORD pid=strtoul(argv[1],nullptr,10),parent=strtoul(argv[2],nullptr,10);
 if(!pid||!parent)return 1;
 HANDLE target=OpenProcess(SYNCHRONIZE,FALSE,pid),owner=OpenProcess(SYNCHRONIZE,FALSE,parent);
 if(!target||!owner)return fail("OpenProcess",HRESULT_FROM_WIN32(GetLastError()));
 CHECK(CoInitializeEx(nullptr,COINIT_MULTITHREADED));
 _setmode(_fileno(stdout),_O_BINARY);
 AUDIOCLIENT_ACTIVATION_PARAMS params{};
 params.ActivationType=AUDIOCLIENT_ACTIVATION_TYPE_PROCESS_LOOPBACK;
 params.ProcessLoopbackParams.TargetProcessId=pid;
 params.ProcessLoopbackParams.ProcessLoopbackMode=PROCESS_LOOPBACK_MODE_INCLUDE_TARGET_PROCESS_TREE;
 PROPVARIANT v{};v.vt=VT_BLOB;v.blob.cbSize=sizeof(params);v.blob.pBlobData=reinterpret_cast<BYTE*>(&params);
 auto cb=Make<Completion>();if(!cb||!cb->ready)return 2;
 ComPtr<IActivateAudioInterfaceAsyncOperation> op;
 CHECK(ActivateAudioInterfaceAsync(VIRTUAL_AUDIO_DEVICE_PROCESS_LOOPBACK,__uuidof(IAudioClient),&v,cb.Get(),op.GetAddressOf()));
 if(WaitForSingleObject(cb->ready,10000)!=WAIT_OBJECT_0)return 3;
 CHECK(cb->result);
 auto client=cb->client;
 WAVEFORMATEX fmt{};fmt.wFormatTag=WAVE_FORMAT_PCM;fmt.nChannels=2;fmt.nSamplesPerSec=44100;fmt.wBitsPerSample=16;fmt.nBlockAlign=4;fmt.nAvgBytesPerSec=176400;
 CHECK(client->Initialize(AUDCLNT_SHAREMODE_SHARED,AUDCLNT_STREAMFLAGS_LOOPBACK|AUDCLNT_STREAMFLAGS_EVENTCALLBACK|AUDCLNT_STREAMFLAGS_AUTOCONVERTPCM,0,0,&fmt,nullptr));
 ComPtr<IAudioCaptureClient> capture;
 CHECK(client->GetService(IID_PPV_ARGS(capture.GetAddressOf())));
 HANDLE event=CreateEventW(nullptr,FALSE,FALSE,nullptr);if(!event)return 2;
 CHECK(client->SetEventHandle(event));CHECK(client->Start());
 if(fwrite("BRDG",1,4,stdout)!=4||fflush(stdout)!=0)return 4;
 HANDLE handles[]={owner,target,event};
 while(true){
  DWORD w=WaitForMultipleObjects(3,handles,FALSE,500);
  if(w==WAIT_OBJECT_0||w==WAIT_OBJECT_0+1)break;
  if(w==WAIT_FAILED)return 2;
  UINT32 next=0;CHECK(capture->GetNextPacketSize(&next));
  while(next){
   BYTE* bytes=nullptr;UINT32 frames=0;DWORD flags=0;
   CHECK(capture->GetBuffer(&bytes,&frames,&flags,nullptr,nullptr));
   std::vector<BYTE> silence;
   if(flags&AUDCLNT_BUFFERFLAGS_SILENT){silence.resize(size_t(frames)*4);bytes=silence.data();}
   size_t n=size_t(frames)*4;
   bool ok=fwrite(bytes,1,n,stdout)==n&&fflush(stdout)==0;
   CHECK(capture->ReleaseBuffer(frames));if(!ok)return 4;
   CHECK(capture->GetNextPacketSize(&next));
  }
 }
 client->Stop();CloseHandle(event);CloseHandle(owner);CloseHandle(target);return 0;
}
