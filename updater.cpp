#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <string>
#include <vector>
#include <filesystem>
#include <fstream>
namespace fs=std::filesystem;
static std::wstring quote(const std::wstring& s){
 std::wstring out=L"\"";unsigned n=0;
 for(wchar_t c:s){if(c==L'\\'){++n;continue;}out.append(c==L'"'?n*2+1:n,L'\\');n=0;out+=c;}
 out.append(n*2,L'\\');return out+L"\"";
}
static void write(const fs::path& p,const std::string& value){std::ofstream o(p,std::ios::binary|std::ios::trunc);o<<value;o.flush();}
static bool launch(const fs::path& exe,const std::vector<std::wstring>& args,PROCESS_INFORMATION& pi,DWORD flags=0){
 std::wstring cmd=quote(exe.wstring());for(auto& a:args)cmd+=L" "+quote(a);
 STARTUPINFOW si{};si.cb=sizeof(si);return CreateProcessW(exe.c_str(),cmd.data(),nullptr,nullptr,FALSE,flags,nullptr,exe.parent_path().c_str(),&si,&pi);
}
int wmain(int argc,wchar_t** argv){
 if(argc!=7)return 2;
 fs::path installer=argv[1],app=argv[2],state=argv[4],ready=argv[5],probe=argv[6];
 HANDLE parent=OpenProcess(SYNCHRONIZE,FALSE,wcstoul(argv[3],nullptr,10));
 if(!parent){write(ready,"error: parent handle "+std::to_string(GetLastError()));return 3;}
 if(!fs::is_regular_file(installer)||!fs::is_regular_file(app)){write(ready,"error: missing file");CloseHandle(parent);return 4;}
 write(ready,"ready");
 if(WaitForSingleObject(parent,60000)!=WAIT_OBJECT_0){CloseHandle(parent);write(state,"error: Bridge did not close");return 5;}
 CloseHandle(parent);SetDllDirectoryW(nullptr);
 SetEnvironmentVariableW(L"PYINSTALLER_RESET_ENVIRONMENT",L"1");
 SetEnvironmentVariableW(L"_PYI_APPLICATION_HOME_DIR",nullptr);
 SetEnvironmentVariableW(L"_PYI_ARCHIVE_FILE",nullptr);
 SetEnvironmentVariableW(L"_PYI_PARENT_PROCESS_LEVEL",nullptr);
 PROCESS_INFORMATION pi{};
 std::vector<std::wstring> args={L"/VERYSILENT",L"/SUPPRESSMSGBOXES",L"/NORESTART",L"/CLOSEAPPLICATIONS",L"/NORESTARTAPPLICATIONS",L"/DIR="+app.parent_path().wstring(),L"/LOG="+(state.parent_path()/L"update-install.log").wstring()};
 bool ok=false;
 if(!launch(installer,args,pi,CREATE_NO_WINDOW))write(state,"error: installer launch "+std::to_string(GetLastError()));
 else{CloseHandle(pi.hThread);DWORD code=1;WaitForSingleObject(pi.hProcess,INFINITE);GetExitCodeProcess(pi.hProcess,&code);CloseHandle(pi.hProcess);ok=code==0;write(state,ok?"ok":"error: installer exit "+std::to_string(code));}
 if(fs::is_regular_file(app)){
  std::vector<std::wstring> args2;if(probe!=L"-")args2={L"--update-probe",probe.wstring()};
  PROCESS_INFORMATION restart{};if(!launch(app,args2,restart)){write(state,"error: restart "+std::to_string(GetLastError()));return 6;}
  CloseHandle(restart.hThread);CloseHandle(restart.hProcess);
 }else{write(state,"error: application missing");return 7;}
 if(ok){std::error_code ec;fs::remove(installer,ec);}return ok?0:8;
}
