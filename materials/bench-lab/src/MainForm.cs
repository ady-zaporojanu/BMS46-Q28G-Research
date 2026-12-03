using System;
using System.IO;
using System.Drawing;
using System.Collections.Generic;
using System.Diagnostics;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;

namespace BmwLab {
public sealed class MainForm : Form {
    readonly ComboBox devices=new ComboBox();
    readonly Button scan=new Button(),identify=new Button(),partial=new Button(),full=new Button(),compare=new Button(),stop=new Button(),logs=new Button();
    readonly CheckBox doubleRead=new CheckBox();
    readonly Button benchWrite=new Button();
    readonly ProgressBar readProgress=new ProgressBar(); string lastBin;
    readonly TextBox output=new TextBox(); readonly Label state=new Label();
    readonly Dictionary<string,Label> values=new Dictionary<string,Label>();
    readonly ToolTip tips=new ToolTip();
    CancellationTokenSource cancel; bool busy,closing;
    static readonly Color Accent=Color.FromArgb(81,210,187),Muted=Color.FromArgb(154,172,194);
    public MainForm() {
        Text="BMW Lab | ECU Reader + Bench Writer 0.9 - in testare"; ClientSize=new Size(1020,800); MinimumSize=new Size(1020,770);
        StartPosition=FormStartPosition.CenterScreen; Font=new Font("Segoe UI",10); BackColor=Color.FromArgb(17,24,35); ForeColor=Color.FromArgb(225,233,244);
        var layout=new TableLayoutPanel{Dock=DockStyle.Fill,Padding=new Padding(24),ColumnCount=1,RowCount=9};
        foreach(int height in new[]{47,31,48,300,88,32}) layout.RowStyles.Add(new RowStyle(SizeType.Absolute,height));
        layout.RowStyles.Add(new RowStyle(SizeType.Absolute,22));
        layout.RowStyles.Add(new RowStyle(SizeType.Percent,100)); layout.RowStyles.Add(new RowStyle(SizeType.Absolute,26)); Controls.Add(layout);
        layout.Controls.Add(new Label{Text="BMW LAB / ECU READER",Dock=DockStyle.Fill,Font=new Font("Segoe UI",20,FontStyle.Bold)},0,0);
        layout.Controls.Add(new Label{Text="BMS46 Q28G  /  Citire partiala, Full logic si scriere normala / fast pe banc",Dock=DockStyle.Fill,ForeColor=Accent},0,1);
        var cable=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=2}; cable.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100)); cable.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,155));
        devices.Dock=DockStyle.Fill; devices.DropDownStyle=ComboBoxStyle.DropDownList; scan.Text="Cauta interfata"; scan.Dock=DockStyle.Fill;
        cable.Controls.Add(devices,0,0); cable.Controls.Add(scan,1,0); layout.Controls.Add(cable,0,2);
        var details=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=2,RowCount=IdentityView.Fields.Length,Padding=new Padding(14),BackColor=Color.FromArgb(25,35,49)};
        details.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,170)); details.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        int row=0; foreach(string key in IdentityView.Fields) {
            details.RowStyles.Add(new RowStyle(SizeType.Percent,100f/IdentityView.Fields.Length));
            var title=new Label{Text=key,Dock=DockStyle.Fill,ForeColor=Muted,TextAlign=ContentAlignment.MiddleLeft}; details.Controls.Add(title,0,row);
            var label=new Label{Text="—",Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,AutoEllipsis=true,Font=new Font("Consolas",12)};
            values[key]=label; details.Controls.Add(label,1,row++);
            if(key=="Firmware Variant") tips.SetToolTip(label,"Extras din Flash ID citit din ECU.");
        } layout.Controls.Add(details,0,3);
        var buttons=new FlowLayoutPanel{Dock=DockStyle.Fill,Padding=new Padding(0,5,0,0)};
        identify.Text="Identifica ECU"; identify.Width=130; identify.Enabled=false;
        partial.Text="Read Partial"; partial.Width=145; partial.Enabled=false; partial.BackColor=Color.FromArgb(35,117,213);
        full.Text="Read Full"; full.Width=120; full.Enabled=false; full.BackColor=Color.FromArgb(35,117,213);
        tips.SetToolTip(full,"Full logic 256 KiB compatibil QuickFlash. Regiunile necitite sunt completate cu FF. Verifica CRC boot, program si calibrare; nu include toate datele fizice ale cipului.");
        compare.Text="Compara BIN"; compare.Width=140;
        stop.Text="Opreste / deconecteaza"; stop.Width=185; stop.Enabled=false;
        logs.Text="Loguri / fisiere"; logs.Width=145;
        tips.SetToolTip(partial,"Citeste 32 KiB o singura data si verifica CRC. Bifeaza Verificare dubla pentru doua citiri comparate. Reluarile de comunicare sunt limitate si raportate.");
        benchWrite.Text="Scriere pe banc";benchWrite.Width=155;
        foreach(var b in new[]{scan,identify,partial,full,compare,stop,logs,benchWrite}) { b.Height=34; b.FlatStyle=FlatStyle.Flat; b.ForeColor=ForeColor; }
        doubleRead.Text="Verificare dubla"; doubleRead.Width=180; doubleRead.Height=34;
        buttons.Controls.AddRange(new Control[]{identify,partial,full,compare,stop,logs,doubleRead,benchWrite}); layout.Controls.Add(buttons,0,4);
        state.Text="Deconectat. Pornirea aplicatiei nu acceseaza ECU."; state.Dock=DockStyle.Fill; state.TextAlign=ContentAlignment.MiddleLeft; layout.Controls.Add(state,0,5);
        readProgress.Dock=DockStyle.Fill; layout.Controls.Add(readProgress,0,6);
        output.Multiline=true; output.ReadOnly=true; output.ScrollBars=ScrollBars.Vertical; output.Dock=DockStyle.Fill; output.BackColor=Color.FromArgb(10,16,24); output.ForeColor=ForeColor; output.Font=new Font("Consolas",9); layout.Controls.Add(output,0,7);
        layout.Controls.Add(new Label{Text="Full logic: zone necitite completate cu FF · Scriere pe banc: doar calibrare neschimbata, profil 0000001.",Dock=DockStyle.Fill,ForeColor=Muted,Font=new Font("Segoe UI",8)},0,8);
        benchWrite.Click+=(s,e)=>{var d=devices.SelectedItem as Device;using(var form=new BenchWriteForm(d==null?null:d.Serial))form.ShowDialog(this);};
        scan.Click+=async (s,e)=>await Scan(); identify.Click+=async (s,e)=>await Run(false);
        partial.Click+=async (s,e)=>await Run(true); compare.Click+=(s,e)=>CompareFiles();
        full.Click+=async (s,e)=>await Run(false,true);
        stop.Click+=(s,e)=>{ if(cancel!=null) { cancel.Cancel(); state.Text="Oprire in curs..."; } };
        logs.Click+=(s,e)=>Process.Start("explorer.exe",Program.Root);
        FormClosing+=(s,e)=>{ if(busy) { e.Cancel=true; closing=true; cancel.Cancel(); state.Text="Deconectare..."; } };
        FormClosed+=(s,e)=>{ tips.Dispose(); };
    }
    void Post(Action action) { if(IsDisposed || Disposing) return; if(InvokeRequired) BeginInvoke(action); else action(); }
    void CompareFiles() {
        try {
            string own=lastBin;
            using(var pick=new OpenFileDialog{Title="Selecteaza BIN-ul citit de BMW Lab",Filter="BIN (*.bin)|*.bin|Toate fisierele|*.*",InitialDirectory=Path.Combine(Program.Root,"reads")}) {
                if(own==null) { if(pick.ShowDialog(this)!=DialogResult.OK) return; own=pick.FileName; }
            }
            using(var pick=new OpenFileDialog{Title="Selecteaza BIN-ul de referinta de aceeasi dimensiune",Filter="BIN (*.bin)|*.bin|Toate fisierele|*.*"}) {
                if(pick.ShowDialog(this)!=DialogResult.OK) return;
                string result=PartialReader.Compare(own,pick.FileName); Append(result);
                Directory.CreateDirectory(Program.LogDir); File.WriteAllText(Path.Combine(Program.LogDir,"comparison_"+DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+".txt"),result);
            }
        } catch(Exception ex) { Append("Comparare: "+ex.Message); }
    }
    void Append(string line) { Post(()=>{ if(output.TextLength>55000) output.Text=output.Text.Substring(output.TextLength-35000); output.AppendText(line+Environment.NewLine); }); }
    void ShowIdentity(Dictionary<string,string> result) {
        var view=new Dictionary<string,string>(result); IdentityView.AddFields(view);
        Post(()=>{ foreach(var key in values.Keys) values[key].Text=view[key]; });
    }
    public void ShowSavedResult(string path) {
        var result=new JavaScriptSerializer().Deserialize<Dictionary<string,string>>(File.ReadAllText(path));
        if(!result.ContainsKey("Source") || result["Source"]!="LIVE ECU") throw new InvalidOperationException("Fisierul nu este un rezultat live salvat.");
        ShowIdentity(result); state.Text="Identificare salvata: "+result["Citit UTC"]+" · Acum deconectat.";
        Append("Rezultat salvat: "+path); Append("Cauta interfata, apoi Identifica ECU sau Read Partial.");
    }
    async Task Scan() {
        scan.Enabled=identify.Enabled=partial.Enabled=full.Enabled=benchWrite.Enabled=false;
        try { var list=await Task.Run(()=>FtdiWire.List()); if(IsDisposed) return; devices.Items.Clear(); foreach(var d in list) devices.Items.Add(d); if(list.Count==1) devices.SelectedIndex=0;
            state.Text=list.Count==0?"Nicio interfata FTDI detectata.":"Selecteaza cablul K+DCAN conectat la banc.";
            identify.Enabled=partial.Enabled=full.Enabled=list.Count>0;
        } catch(Exception ex) { if(!IsDisposed) { state.Text="Enumerarea a esuat."; Append(ex.Message); } }
        finally { if(!IsDisposed) scan.Enabled=benchWrite.Enabled=true; }
    }
    public async Task StartPartial(string serial) {
        await Scan(); if(IsDisposed) return;
        for(int i=0;i<devices.Items.Count;i++) if(((Device)devices.Items[i]).Serial==serial) { devices.SelectedIndex=i; await Run(true); return; }
        state.Text="Adaptorul solicitat nu este disponibil.";
    }
    async Task Run(bool readPartial,bool readFull=false) {
        var selected=devices.SelectedItem as Device; if(selected==null) { state.Text="Selecteaza explicit interfata FTDI."; return; }
        int passes=doubleRead.Checked?2:1;
        busy=true; cancel=new CancellationTokenSource(); scan.Enabled=identify.Enabled=partial.Enabled=full.Enabled=compare.Enabled=doubleRead.Enabled=devices.Enabled=benchWrite.Enabled=false; stop.Enabled=true;
        readProgress.Value=0; if(readPartial || readFull) lastBin=null;
        foreach(var label in values.Values) label.Text="—";
        state.Text="Identifying ECU..."; output.Clear();
        try {
            if(readFull) {
                var result=await Task.Run(()=>Program.ReadFull(selected.Serial,Append,ShowIdentity,p=>Post(()=>{readProgress.Value=p.Percent;state.Text="Read Full: citirea "+p.Pass+"/"+p.TotalPasses+" · "+p.Bytes+"/"+FullPlan.TransferredBytes+" bytes · "+p.Percent+"%";}),cancel.Token,passes));
                lastBin=result.BinPath;state.Text="Full logic salvat · "+result.ReadPasses+" citiri · 3 CRC valide · "+result.ReadSeconds.ToString("F1")+" s · Reluari: "+result.ReadRetries;
                Append(FullReader.CoverageNote+"\r\nSalvat: "+result.BinPath+"\r\nRaport: "+result.ReportPath);
            } else if(readPartial) {
                var result=await Task.Run(()=>Program.ReadPartial(selected.Serial,Append,ShowIdentity,p=>Post(()=>{readProgress.Value=p.Percent; state.Text="Read Partial: citirea "+p.Pass+"/"+p.TotalPasses+" · "+p.Bytes+"/32768 bytes · "+p.Percent+"%";}),cancel.Token,passes));
                lastBin=result.BinPath; state.Text="Partial salvat · "+(result.ReadPasses==2?"2 citiri identice":"1 citire")+" · CRC "+(result.CrcValid?"VALID":"INVALID - date pastrate nemodificate")+" · "+result.ReadSeconds.ToString("F1")+" s · Reluari: "+result.ReadRetries;
                Append("Salvat: "+result.BinPath+"\r\nRaport: "+result.ReportPath);
            } else { var result=await Task.Run(()=>Program.Identify(selected.Serial,Append,cancel.Token)); ShowIdentity(result); state.Text="Identificare finalizata. Interfata eliberata."; }
        } catch(OperationCanceledException) { state.Text="Oprit. Interfata eliberata."; }
          catch(Exception ex) { state.Text="Sesiune oprita. Interfata eliberata."; Append("EROARE: "+ex.Message); }
        finally { busy=false; cancel.Dispose(); cancel=null;
            scan.Enabled=identify.Enabled=partial.Enabled=full.Enabled=compare.Enabled=doubleRead.Enabled=devices.Enabled=benchWrite.Enabled=true; stop.Enabled=false; if(closing) Close(); }
    }
}
}
