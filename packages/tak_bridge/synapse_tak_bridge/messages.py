"""A private descriptor pool for the TAK v1 wire layout. No protoc needed at runtime.

Wire numbers checked independently against TAK Product Center commoncommo.
Keeping the descriptors local avoids collisions with other Python TAK packages.
"""

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

Field = descriptor_pb2.FieldDescriptorProto
_TYPES = {
    "str": Field.TYPE_STRING,
    "u32": Field.TYPE_UINT32,
    "u64": Field.TYPE_UINT64,
    "double": Field.TYPE_DOUBLE,
    "bytes": Field.TYPE_BYTES,
}
_LAYOUT = {
    "Contact": "endpoint:str callsign:str altendpoints:str",
    "Group": "name:str role:str",
    "PrecisionLocation": "geopointsrc:str altsrc:str",
    "Status": "battery:u32",
    "Takv": "device:str platform:str os:str version:str",
    "Track": "speed:double course:double",
    "Extension": "extensionId:u32 data:bytes",
    "Detail": (
        "xmlDetail:str contact:Contact group:Group precisionLocation:PrecisionLocation "
        "status:Status takv:Takv track:Track extensionDetails:Extension*"
    ),
    "CotEvent": (
        "type:str access:str qos:str opex:str uid:str sendTime:u64 startTime:u64 "
        "staleTime:u64 how:str lat:double lon:double hae:double ce:double le:double "
        "detail:Detail caveat:str releasableTo:str"
    ),
    "TakControl": "minProtoVersion:u32 maxProtoVersion:u32 contactUid:str extensionIds:u32*",
    "TakMessage": "takControl:TakControl cotEvent:CotEvent",
}


def _message_class():
    file = descriptor_pb2.FileDescriptorProto(
        name="synapse_tak.proto", syntax="proto3", package="synapse.tak.v1"
    )
    for name, layout in _LAYOUT.items():
        message = file.message_type.add(name=name)
        for number, spec in enumerate(layout.split(), 1):
            key, typ = spec.split(":")
            repeated = typ.endswith("*")
            typ = typ.rstrip("*")
            field = message.field.add(
                name=key,
                number=number,
                label=Field.LABEL_REPEATED if repeated else Field.LABEL_OPTIONAL,
                type=_TYPES.get(typ, Field.TYPE_MESSAGE),
            )
            if typ not in _TYPES:
                field.type_name = ".synapse.tak.v1." + typ
    pool = descriptor_pool.DescriptorPool()
    pool.Add(file)
    return message_factory.GetMessageClass(pool.FindMessageTypeByName("synapse.tak.v1.TakMessage"))


TakMessage = _message_class()
