// Narrow format coverage diagnostic, not a status labeler or Markdown parser.
export function inspect(text){
 const lines=text.split(/\r?\n/);let fence=null,invalid=false;const visible=[];
 if(text.includes("<!--")||text.includes("-->")||/^ {0,3}<\/?[a-z]/im.test(text))invalid=true;
 for(const line of lines){const m=line.match(/^ {0,3}(`{3,}|~{3,})(.*)$/);if(fence){if(m&&m[1][0]===fence[0]&&m[1].length>=fence.length&&!m[2].trim())fence=null;continue}if(m){fence=m[1];continue}visible.push(line);}
 const candidates=[];let malformed=0,inline=0,heading=0;
 for(let i=0;i<visible.length;i++){const line=visible[i];let m=line.match(/^ {0,3}(?:status:|\*\*status:\*\*|\*\*status\*\*:)[ \t]*(?:([a-z]+)|\*\*([a-z]+)\*\*)[ \t]*$/i);
 if(m){inline++;candidates.push((m[1]||m[2]).toLowerCase());}
 else if(/^ {0,3}#{1,6}[ \t]+status[ \t]*#*[ \t]*$/i.test(line)){heading++;const block=[];for(const x of visible.slice(i+1)){if(/^ {0,3}#{1,6}(?:[ \t]|$)/.test(x))break;if(x.trim())block.push(x)}const z=block.length===1?block[0].match(/^ {0,3}([a-z]+)[ \t]*$/i):null;candidates.push(z?z[1].toLowerCase():null)}
 else if(/^ {0,3}(?:\*\*)?status(?:\*\*)?:/i.test(line)){malformed++;candidates.push(null)}
 }
 const recognized=!invalid&&!fence&&candidates.length===1&&["accepted","proposed","rejected","deprecated","superseded"].includes(candidates[0]);
 return {recognized_status_format:recognized,inline_fields:inline,heading_fields:heading,malformed_fields:malformed,html_or_comment:invalid,unclosed_fence:!!fence,has_frontmatter:lines[0]?.trim()==="---",line_count:lines.length,scope:"format only; status value deliberately not retained"};
}
