// Synthetic loopback adapter only. Production sign-in is intentionally unavailable.
#include <cstdio>
#include <cstring>
#include <string_view>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <winhttp.h>

struct Handle {
    HINTERNET value;
    ~Handle(){if(value) WinHttpCloseHandle(value);}
};
bool receive(char *buf, unsigned cap){
    Handle api{WinHttpOpen(L"SentryFixture/1", WINHTTP_ACCESS_TYPE_NO_PROXY,
                           WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS,0)};
    if(!api.value || !WinHttpSetTimeouts(api.value,3000,3000,3000,3000)) return false;
    Handle conn{WinHttpConnect(api.value,L"127.0.0.1",8197,0)};
    if(!conn.value) return false;
    Handle req{WinHttpOpenRequest(conn.value,L"GET",L"/mock/v1/current",nullptr,
                                 WINHTTP_NO_REFERER,WINHTTP_DEFAULT_ACCEPT_TYPES,0)};
    DWORD disable=WINHTTP_DISABLE_REDIRECTS | WINHTTP_DISABLE_AUTHENTICATION | WINHTTP_DISABLE_COOKIES;
    if(!req.value || !WinHttpSetOption(req.value,WINHTTP_OPTION_DISABLE_FEATURE,&disable,sizeof disable)
       || !WinHttpSendRequest(req.value,WINHTTP_NO_ADDITIONAL_HEADERS,0,nullptr,0,0,0)
       || !WinHttpReceiveResponse(req.value,nullptr)) return false;
    DWORD status=0,n=sizeof status;
    if(!WinHttpQueryHeaders(req.value,WINHTTP_QUERY_STATUS_CODE|WINHTTP_QUERY_FLAG_NUMBER,
                           nullptr,&status,&n,nullptr) || status!=200) return false;
    unsigned used=0;
    while(used<cap-1){
        DWORD got=0;
        if(!WinHttpReadData(req.value,buf+used,cap-1-used,&got))return false;
        if(!got){buf[used]=0;return used>0;}
        if(std::memchr(buf+used,0,got))return false;
        used+=got;
    }
    return false;
}
#endif
int main(int argc,char** argv){
    char body[256]={};
    if(argc!=2){
        std::puts("Prueba local: use el paquete con py -3 -B smoke.py");
        return 2;
    }
    if(std::strcmp(argv[1],"--fixture-stdin")==0){
        const auto count=std::fread(body,1,sizeof body,stdin);
        if(count>=sizeof body-1 || std::memchr(body,0,count) || std::ferror(stdin))return 3;
    }
#ifdef _WIN32
    else if(std::strcmp(argv[1],"--local-test")==0){
        if(!receive(body,sizeof body)){std::puts("Sin acceso o servicio no disponible");return 4;}
    }
#endif
    else return 2;
    std::string_view text(body);
    auto take=[&](){
        const auto pos=text.find(' ');
        const auto token=text.substr(0,pos);
        text=pos==text.npos ? std::string_view{} : text.substr(pos+1);
        return token;
    };
    if(take()!="SENTRY2" || take()!="norte" || take()!="EL-01")return 3;
    const auto rev=take(), state=take(), alert=take();
    if(text!="NO_LINKED_CAPTURE\n" || rev.size()<2 || rev.size()>5 || rev[0]!='R'
       || rev[1]=='0' || rev.find_first_not_of("0123456789",1)!=rev.npos)return 3;
    if(state=="NONE"){
        if(alert!="-")return 3;
    }else{
        if((state!="REVIEW" && state!="ACK") || alert.substr(0,6)!="EL-01/"
            || alert.size()>128 || alert.size()<8 ||
            alert.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_./-")!=alert.npos)
            return 3;
        const auto path=alert.substr(6);
        const auto split=path.find('/');
        if(split==path.npos) return 3;
        const auto used=path.substr(0,split), target=path.substr(split+1);
        const auto digits=[](std::string_view value) {
            return !value.empty() && value.front()!='0' &&
                   value.find_first_not_of("0123456789")==value.npos;
        };
        if (used==rev) {
            if (target.substr(0,9)=="hallazgo-") {
                if (!digits(target.substr(9))) return 3;
            } else if (target.substr(0,15)!="M-01/synthetic-" || target.size()<=18 ||
                       target.substr(target.size()-3)!="-v1" ||
                       target.substr(15,target.size()-18).find_first_not_of("abcdefghijklmnopqrstuvwxyz")!=target.npos) {
                return 3;
            }
        } else if (target!=rev || used.size()<2 || used.size()>5 ||
                   used.front()!='R' || !digits(used.substr(1)) ||
                   used.size()>rev.size() || (used.size()==rev.size() && used>=rev)) {
            return 3;
        }
    }
    std::printf("SENTRY | PRUEBA LOCAL | Norte | EL-01 | Plano vigente %.*s\n",int(rev.size()),rev.data());
    if(state=="NONE")std::puts("Sin alertas pendientes.");
    else std::printf("Pausa: requiere revision | %.*s | %s\n",int(alert.size()),alert.data(),
                     state=="ACK"?"Acuse registrado":"Pendiente");
    std::puts("Sin captura vinculada. Sin autorizacion de trabajos.");
    return 0;
}
