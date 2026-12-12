"""Feed PSX CONF_STR field zero to the original Main core-name and section logic."""
from pathlib import Path
import os,re,subprocess as sp
main=Path(os.environ['MAIN'])
out=Path(os.environ['OUT'])
cfg=(main/'cfg.cpp').read_text()
io=(main/'user_io.cpp').read_text()
field=re.search(r'"(PSX);SS3E000000:400000;"',Path('PSX.sv').read_text())[1]
assert io.index('user_io_read_core_name();',io.index('core_type = (fpga_core_id()'))<io.index('cfg_parse();',io.index('core_type = (fpga_core_id()'))<io.index('app_restart(path, xml, main);')
for key in ('MAIN','VGA_SCALER','FORCED_SCANDOUBLER','VGA_MODE','DIRECT_VIDEO'):
    assert '{ "'+key+'",' in cfg
assert 'if (!strcasecmp(cfg.vga_mode, "ypbpr")) cfg.vga_mode_int = 1;' in cfg
def cut(s,start,end):
    a=s.index(start)
    return s[a:s.index(end,a)]
test='''#include <cassert>
#include <cstdio>
#include <cstring>
#include <strings.h>
static char core_name[32],orig_name[32],ovr_name[32],name[]="@NAME@";
static bool has_video_sections,using_video_section;
static int is_no_type;
static char* user_io_get_confstr(int i){assert(!i);return name;}
static int is_arcade(){return 0;}
static int arcade_is_vertical(){return 0;}
#define ini_parser_debugf(...) ((void)0)
'''.replace('@NAME@',field)
test+='\n'.join(l for l in cfg.splitlines() if l.startswith(('#define INI_SECTION_','#define INCL_SECTION','#define INI_LINE_SIZE')))+'\n'
test+=cut(io,'char *user_io_get_core_name(int orig)','char *user_io_get_core_name2()')
test+=cut(io,'void user_io_read_core_name()\n{','int substrcpy')
test+=cut(cfg,'static int ini_get_section(', 'static void ini_parse_numeric(')
test+='''
int main(){
    user_io_read_core_name();
    assert(!strcmp(user_io_get_core_name(0),"PSX"));
    char psx[]="[PSX]",other[]="[Saturn]",wild[]="[ps*]",alt[]="[PSX]";
    assert(ini_get_section(psx,"")==1 && ini_get_section(other,"")==0 && ini_get_section(wild,"")==1);
    strcpy(ovr_name,"Alias");user_io_read_core_name();
    assert(!strcmp(user_io_get_core_name(0),"Alias") && ini_get_section(alt,"")==1);
    puts("PASS PSX core name, original/alias INI match, reject unrelated core");
}'''
(out/'name.cpp').write_text(test)
sp.run(['c++','-std=c++17','-Wall','-Wextra','-Werror',out/'name.cpp','-o',out/'name'],check=True)
sp.run([out/'name'],check=True)
