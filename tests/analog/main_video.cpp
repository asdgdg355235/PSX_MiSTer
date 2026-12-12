// Compile Main's complete video translation unit. Stub only its external services.
#include <cassert>
#include <vector>
#include "video.cpp"
cfg_t cfg{};
static int profile,irq_enable=-1,reads,cec,video_words;
static unsigned long now;
static FILE *trace;
static int pending=-1;
static std::vector<unsigned> words;
static bool ordinary(){return profile==4;}
void DisableIO(){
    if(pending>=0){
        if(pending==UIO_SET_VIDEO)video_words+=words.size();
        if(!ordinary() && (pending==0x20 || pending==0x27 || pending==0x2a ||
            pending==0x2b || pending==0x2f || pending==0x37 || pending==0x3a ||
            pending==0x3e || pending==0x40 || pending==0x44)){
            fprintf(trace,"%d %zu",pending,words.size());
            for(auto x:words)fprintf(trace," %u",x);
            fprintf(trace,"\n");
        }
    }
    pending=-1;words.clear();
}
uint16_t fpga_spi(uint16_t v){words.push_back(v);return 0;}
uint16_t spi_uio_cmd_cont(uint16_t v){
    assert(pending<0);pending=v;
    if(v==UIO_SET_GAMMA)return 1;
    if(!ordinary())return 0;
    switch(v){
        case UIO_SET_VIDEO:return 3;
        case UIO_SET_FBUF:case UIO_SHADOWMASK:case UIO_HDMI_INT:return 1;
        case UIO_SET_FLTNUM:return 6;
        default:return 0;
    }
}
uint16_t spi_uio_cmd(uint16_t v){auto x=spi_uio_cmd_cont(v);DisableIO();return x;}
uint8_t spi_uio_cmd8(uint8_t v,uint8_t data){auto x=spi_uio_cmd_cont(v);fpga_spi(data);DisableIO();return x;}
uint16_t spi_uio_cmd16(uint8_t v,uint16_t data){auto x=spi_uio_cmd_cont(v);fpga_spi(data);DisableIO();return x;}
int i2c_open(int addr,int,int,int *bus){if(bus)*bus=1;return profile==0?-1:addr;}
int i2c_smbus_write_byte_data(int fd,uint8_t a,uint8_t v){
    if(fd==0x39 && a==0x94)irq_enable=v;
    return fd<0?-1:0;
}
int i2c_smbus_read_byte_data(int fd,uint8_t a){
    // Count the three packet-enable register reads separately from EDID retries.
    static int packets=0;
    if(fd==0x39 && a==0x40)assert(++packets<=3);
    else assert(++reads<=2*20*(2+256));
    if(fd<0)return -1;
    if(fd==0x39 && a==0x42)return profile>=2?0x60:0;
    if(fd==0x39 && a==0x96)return profile>=3?4:0;
    if(fd==0x3f && (a>=1 && a<=6))return ordinary()?255:0;
    return 0;
}
unsigned long GetTimer(unsigned long n){return now+n;}
unsigned long CheckTimer(unsigned long end){now+=10;return now>=end;}
void hexdump(void*,uint16_t,uint16_t){}
void cec_poll(){cec++;}
int fpga_get_hdmi_int(){assert(ordinary());return 0;}
void *shmem_map(uint32_t,uint32_t){static uint32_t placeholder;return &placeholder;}
int FileExists(const char*,int){return 0;}
int PathIsDir(const char*,int){return 0;}
int FileLoadConfig(const char*,void*,int){return 0;}
int FileSave(const char*,void*,int){return 0;}
int FileSaveConfig(const char*,void*,int){return 0;}
fileTextReader::fileTextReader():size(0),buffer(nullptr),pos(nullptr){}
fileTextReader::~fileTextReader(){}
bool FileOpenTextReader(fileTextReader*,const char*){return false;}
const char* FileReadLine(fileTextReader*){return nullptr;}
const char* getFullPath(const char* n){return n;}
char *user_io_get_core_name(int){static char n[]="PSX";return n;}
char *user_io_get_core_name2(){return user_io_get_core_name(0);}
void user_io_send_buttons(char){}
void user_io_status_set(const char*,uint32_t,int){}
uint16_t altcfg(int){return 0;}
char is_menu(){return 0;}
char is_minimig(){return 0;}
int menu_present(){return 0;}
void minimig_set_adjust(char){}
int arcade_get_direction(){return 0;}
int OsdGetRotation(bool){return 0;}
void set_vga_fb(int){}
void input_switch(int){}
void Info(const char*,int,int,int,int){}
void cfg_parse(){}
bool cfg_has_video_sections(){return false;}
void cfg_error(const char*,...){}
const char* cfg_get_name(uint8_t){return "MiSTer.ini";}
const char* cfg_get_short_name(uint8_t){return "MiSTer";}
void yc_parse(yc_mode*,int){}
// OS-specific MiSTer_fb sysfs submission stops at the asynchronous queue.
void offload_add_work(std::function<void()> job){assert(job);puts("mock framebuffer sysfs queue");}
uint8_t _binary_logo_png_start[1],_binary_logo_png_end[1];
int main(int argc,char **argv){
    assert(argc==3);
    profile=atoi(argv[1]);trace=fopen(argv[2],"a");assert(trace);
    cfg.vga_mode_int=1;
    video_init();
    video_poll();
    video_fb_enable(1,1);
    assert(video_fb_state()==ordinary());
    video_fb_enable(0,1);
    assert(!video_fb_state() && pending<0);
    assert(hdmi_has_int()==ordinary() && bool(cec)==ordinary());
    assert(irq_enable==(profile==0?-1:ordinary()?192:0));
    assert(video_words>=26);
    assert(bool(is_edid_valid())==ordinary());
    if(profile==3)assert(reads==2*20*258);
    fclose(trace);
    printf("PASS Main video_init case %d IRQ enable %d EDID reads %d mode words %d CEC %d\n",profile,irq_enable,reads,video_words,cec);
}
