use nekko_loop::{
    Cancel, ChatRequest, Chunk, ChunkStream, ModelClient, RunOptions, ToolRunner, run_agent,
};
use serde_json::{Value, json};
use std::io::{self, Write};

fn exchange(v: Value) -> Value {
    println!("{v}");
    io::stdout().flush().unwrap();
    let mut line = String::new();
    io::stdin().read_line(&mut line).unwrap();
    serde_json::from_str(&line).unwrap()
}
struct Stream(Vec<Chunk>);
impl ChunkStream for Stream {
    async fn next(&mut self) -> Option<Result<Chunk, String>> {
        self.0.pop().map(Ok)
    }
}
struct Client;
impl ModelClient for Client {
    type Stream = Stream;
    async fn chat(&self, req: ChatRequest, _: Cancel) -> Result<Stream, String> {
        let answer = exchange(json!({"messages":req.messages}));
        let chunk = if answer == "READ" {
            Chunk::ToolCall(
                json!({"name":"read_file","id":"call1","input":{"path":"promptsets.py"}}),
            )
        } else {
            Chunk::Text(answer.as_str().unwrap().into())
        };
        Ok(Stream(vec![Chunk::Done, chunk]))
    }
}
impl ToolRunner for Client {
    async fn run(&self, call: &Value) -> Result<Value, String> {
        let result = exchange(json!({"call":call}));
        Ok(json!({"toolCallId":call["id"],"output":result}))
    }
}
#[tokio::main(flavor = "current_thread")]
async fn main() {
    loop {
        let task = exchange(json!({"ready":true}));
        if task.is_null() {
            break;
        }
        let mut history = vec![json!({"role":"user","content":task,"createdAt":1,"id":"u"})];
        run_agent(RunOptions {
            session_id:"bench".into(),model:"local".into(),system:String::new(),history:&mut history,
            tools:vec![json!({"name":"read_file","description":"Read fixture","parameters":{"type":"object"}})],
            temperature:None,effort:None,think:None,prompt_caching:Some(false),max_history_turns:None,
            context_window:Some(8192.0),max_output_tokens:None,image_input:None,resume:false,
            cancel:Cancel::default(),steering:Default::default(),
        }, &Client,&Client,&mut |_,_|{}).await;
        println!("{}", json!({"final":history.last().unwrap()["content"]}));
    }
}
