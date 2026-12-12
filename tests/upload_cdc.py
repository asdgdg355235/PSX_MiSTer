"""Asynchronous safety properties over the production request and drain path."""
from pathlib import Path as P
import subprocess as sp,os
d=P(os.environ['OUT'])/'async-proof'
d.mkdir(exist_ok=True)
src=P('sys/component_upload.sv').read_text()
assert src.count('endmodule')==1
# Overapproximate CRC/count acceptance. Any COMMIT during loading when ready
# can raise the request. The single-domain proof checks the exact predicate.
predicate='pos==2 && loading && ready && count==4913 && {crc_hi,crc_lo}==~crc'
assert src.count(predicate)==1
src=src.replace(predicate,'loading && ready && accept').replace('reg request =', '(* anyseq *) wire accept; reg request =')
src=src.replace('endmodule', '''
// Output-selected comes from a pipe with six trailing stages after enable.
reg [6:0] in_flight=0;
always @(posedge vid_clk or posedge vid_reset[1])
    if(vid_reset[1]) in_flight<=0; else in_flight<={in_flight[5:0],enabled};
always @* begin
    if(wr) begin
        assert(!enabled && !applied && !acknowledged);
        assert(!( |in_flight ));
    end
    if(enabled) assert(applied);
    // Video can resume before the first post-reset system edge.
    if(sys_reset[1]) assert(!applied && !enabled && !acknowledged && req_sync==0);
end
reg seen_edge=0;
always @(posedge vid_clk) begin
    seen_edge<=1;
    if(seen_edge && enabled && !$past(enabled)) begin
        assert($past(vs && !last_vs && req_sync[1] && mode_sync[1]));
    end
end
endmodule''')
(d/'cdc.sv').write_text(src)
(d/'cdc.sby').write_text('''[options]
mode prove
multiclock on
[engines]
abc pdr
[script]
read -formal cdc.sv
prep -top component_upload -flatten
[files]
cdc.sv
''')
sp.run(['sby','-f','cdc.sby'],cwd=d,check=True)
